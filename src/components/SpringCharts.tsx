"use client";

import React from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceDot,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { estimarRelaxacao48h, MolaCompressaoResult, TipoFabricacao } from "@/lib/springs/engine";
import { shearModulus } from "@/lib/springs/materials";

export function CompressionCharts({
  res,
  fabricacao,
}: {
  res: MolaCompressaoResult;
  fabricacao: TipoFabricacao;
}) {
  // 1. Curva F x s
  const sc = Math.max(res.geometria.sc_mm, 1);
  const fsData = Array.from({ length: 30 }, (_, i) => {
    const s = (sc * i) / 29;
    return {
      s: Math.round(s * 100) / 100,
      F: Math.round(res.constantes.R_N_mm * s * 100) / 100,
    };
  });

  // 2. Curva G(T)
  const gtData = Array.from({ length: 28 }, (_, i) => {
    const curva = res.material.curvaGTemp;
    const min = curva?.length ? Math.min(...curva.map(([t]) => t)) : 20;
    const max = curva?.length ? Math.max(...curva.map(([t]) => t)) : 560;
    const T = min + ((max - min) * i) / 27;
    return { T, G: Math.round(shearModulus(res.material, T)) };
  });

  // 3. Curva Goodman
  const gm = res.goodman;
  const goodmanData = [
    { tauKU: 0, limite: gm.tau_kO_0_MPa, diag: 0 },
    { tauKU: gm.tau_kU_joelho_MPa, limite: gm.tau_kO_max_MPa, diag: gm.tau_kU_joelho_MPa },
    { tauKU: gm.tau_kO_max_MPa, limite: gm.tau_kO_max_MPa, diag: gm.tau_kO_max_MPa },
  ];

  // 4. Relaxação 48h
  const tauMax = Math.max(res.pontos.P2.tau_MPa * 1.25, 850);
  const relaxData = Array.from({ length: 20 }, (_, i) => {
    const tau = 200 + ((tauMax - 200) * i) / 19;
    return {
      tau: Math.round(tau),
      t20: estimarRelaxacao48h(res.material, fabricacao, res.geometria.d_mm, tau, 20).relaxacao_48h_pct,
      t40: estimarRelaxacao48h(res.material, fabricacao, res.geometria.d_mm, tau, 40).relaxacao_48h_pct,
      t80: estimarRelaxacao48h(res.material, fabricacao, res.geometria.d_mm, tau, 80).relaxacao_48h_pct,
    };
  });

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      {/* F x s */}
      <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
        <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">Curva Força × Deflexão (F × s)</h3>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={fsData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="s" stroke="#94a3b8" fontSize={11} unit=" mm" />
              <YAxis stroke="#94a3b8" fontSize={11} unit=" N" />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
              <Legend verticalAlign="bottom" height={28} />
              <Line type="monotone" dataKey="F" name={`R = ${res.constantes.R_N_mm} N/mm`} stroke="#38bdf8" strokeWidth={2.5} dot={false} />
              <ReferenceLine x={res.geometria.sn_mm} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "sn", fill: "#fbbf24", fontSize: 11 }} />
              <ReferenceDot x={res.pontos.P2.s_mm} y={res.pontos.P2.F_N} r={5} fill="#22c55e" stroke="#fff" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* G(T) */}
      <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
        <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">Módulo de Cisalhamento G(T)</h3>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={gtData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="T"
                type="number"
                domain={["dataMin", "dataMax"]}
                stroke="#94a3b8"
                fontSize={11}
                tickFormatter={(v: number) => `${Math.round(v)} °C`}
              />
              <YAxis stroke="#94a3b8" fontSize={11} domain={["auto", "auto"]} />
              <Tooltip
                contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }}
                labelFormatter={(v) => `${Math.round(Number(v))} °C`}
                formatter={(value) => [`${Math.round(Number(value))} MPa`, "G(T)"]}
              />
              <Legend verticalAlign="bottom" height={28} />
              <Line type="monotone" dataKey="G" name="G(T) [MPa]" stroke="#a855f7" strokeWidth={2.5} dot={false} />
              {(!res.material.curvaGTemp?.length || (res.temperatura_C >= Math.min(...res.material.curvaGTemp.map(([t]) => t)) && res.temperatura_C <= Math.max(...res.material.curvaGTemp.map(([t]) => t)))) && <ReferenceDot x={res.temperatura_C} y={res.constantes.G_MPa} r={5} fill="#ef4444" stroke="#fff" />}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Goodman */}
      <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
        <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">
          Goodman — estimativa não validada (N ≥ {res.nLimiteVidaInfinita.toExponential(0)})
        </h3>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={goodmanData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="tauKU" type="number" stroke="#94a3b8" fontSize={11} unit=" MPa" />
              <YAxis stroke="#94a3b8" fontSize={11} unit=" MPa" />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
              <Legend verticalAlign="bottom" height={28} />
              <Line type="linear" dataKey="limite" name="Limite τkO" stroke="#22c55e" strokeWidth={2.5} dot={false} />
              <Line type="linear" dataKey="diag" name="τkO = τkU" stroke="#64748b" strokeDasharray="4 4" dot={false} />
              <ReferenceDot
                x={gm.tau_kU_MPa}
                y={gm.tau_kO_MPa}
                r={6}
                fill={gm.aprovado_vida_infinita ? "#22c55e" : "#ef4444"}
                stroke="#fff"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Relaxação 48h */}
      {res.relaxacao48h.foraFaixa ? <div className="rounded-md border border-amber-300 p-4 text-sm text-amber-800 dark:text-amber-200">Relaxação: dados insuficientes para o material, diâmetro ou temperatura de operação.</div> : <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
        <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">Relaxação Térmica Estimada (48 h)</h3>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={relaxData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="tau" stroke="#94a3b8" fontSize={11} unit=" MPa" />
              <YAxis stroke="#94a3b8" fontSize={11} unit="%" />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
              <Legend verticalAlign="bottom" height={28} />
              <Line type="monotone" dataKey="t20" name="20 °C" stroke="#38bdf8" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="t40" name="40 °C" stroke="#f59e0b" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="t80" name="80 °C" stroke="#ef4444" strokeWidth={2} dot={false} />
              <ReferenceDot x={res.relaxacao48h.tau_MPa} y={res.relaxacao48h.relaxacao_48h_pct ?? 0} r={5} fill="#a855f7" stroke="#fff" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>}
    </div>
  );
}

export function TensionChart({
  F0,
  R,
  sTrabalho,
  Fmax,
}: {
  F0: number;
  R: number;
  sTrabalho: number;
  Fmax: number;
}) {
  const sMax = Math.max(sTrabalho * 1.25, 1);
  const data = Array.from({ length: 25 }, (_, i) => {
    const s = (sMax * i) / 24;
    return {
      s: Math.round(s * 100) / 100,
      F: Math.round((F0 + R * s) * 100) / 100,
    };
  });

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">
        Curva Força × Curso — Tração (F × s)
      </h3>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" strokeOpacity={0.35} />
            <XAxis dataKey="s" stroke="#64748b" fontSize={11} unit=" mm" />
            <YAxis stroke="#64748b" fontSize={11} unit=" N" />
            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }} />
            <Legend verticalAlign="bottom" height={28} />
            <Line type="monotone" dataKey="F" name={`F(s) = ${F0} + ${R}·s`} stroke="#0284c7" strokeWidth={2.5} dot={false} />
            <ReferenceLine y={F0} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "F0", fill: "#d97706", fontSize: 11 }} />
            <ReferenceDot x={sTrabalho} y={Fmax} r={5} fill="#22c55e" stroke="#fff" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function TorsionChart({
  Rgrau,
  anguloGraus,
  momentoNmm,
}: {
  Rgrau: number;
  anguloGraus: number;
  momentoNmm: number;
}) {
  const angMax = Math.max(anguloGraus * 1.25, 10);
  const data = Array.from({ length: 25 }, (_, i) => {
    const ang = (angMax * i) / 24;
    return {
      ang: Math.round(ang * 100) / 100,
      M: Math.round(Rgrau * ang * 100) / 100,
    };
  });

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">
        Curva Momento × Ângulo — Torção (M × α)
      </h3>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" strokeOpacity={0.35} />
            <XAxis dataKey="ang" stroke="#64748b" fontSize={11} unit="°" />
            <YAxis stroke="#64748b" fontSize={11} unit=" N·mm" />
            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }} />
            <Legend verticalAlign="bottom" height={28} />
            <Line type="monotone" dataKey="M" name={`R = ${Rgrau} N·mm/°`} stroke="#0284c7" strokeWidth={2.5} dot={false} />
            <ReferenceDot x={anguloGraus} y={momentoNmm} r={5} fill="#22c55e" stroke="#fff" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function DiscSpringChart({
  h0,
  sPrato,
  serieEmp,
  paraleloEmp,
  forcaEm,
  Fconjunto,
  sConjunto,
}: {
  h0: number;
  sPrato: number;
  serieEmp: number;
  paraleloEmp: number;
  forcaEm: (s: number) => number;
  Fconjunto: number;
  sConjunto: number;
}) {
  const sMaxPrato = Math.max(h0, sPrato, 0.2);
  const data = Array.from({ length: 30 }, (_, i) => {
    const sp = (sMaxPrato * i) / 29;
    return {
      s: Math.round(sp * serieEmp * 100) / 100,
      F: Math.round(forcaEm(sp) * paraleloEmp * 100) / 100,
    };
  });
  const sLim75 = Math.round(0.75 * h0 * serieEmp * 100) / 100;

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <h3 className="mb-3 text-sm font-semibold text-slate-800 dark:text-slate-200">
        Curva Força × Deflexão — Mola Prato ({serieEmp}S × {paraleloEmp}P)
      </h3>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" strokeOpacity={0.35} />
            <XAxis dataKey="s" stroke="#64748b" fontSize={11} unit=" mm" />
            <YAxis stroke="#64748b" fontSize={11} unit=" N" />
            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }} />
            <Legend verticalAlign="bottom" height={28} />
            <Line type="monotone" dataKey="F" name="F conjunto [N]" stroke="#0284c7" strokeWidth={2.5} dot={false} />
            <ReferenceLine x={sLim75} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "0,75·h0", fill: "#d97706", fontSize: 11 }} />
            <ReferenceDot x={sConjunto} y={Fconjunto} r={5} fill="#22c55e" stroke="#fff" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
