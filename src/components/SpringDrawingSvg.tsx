"use client";

import React from "react";
import { MolaCompressaoResult, TipoExtremidade } from "@/lib/springs/engine";

export function CompressionDrawingSvg({
  res,
  extremidade,
}: {
  res: MolaCompressaoResult;
  extremidade: TipoExtremidade;
}) {
  const g = res.geometria;
  const retificada = extremidade === "fechada_retificada";
  const coils = Math.max(4, Math.min(Math.round(g.n), 10));

  const xCenter = 135;
  const yTop = 36;
  const yBot = 216;
  const h = yBot - yTop;
  const rCoil = 52;
  const rWire = Math.max(4.5, Math.min(9.5, (g.d_mm / g.D_mm) * 65));

  const step = h / coils;
  const lines: React.ReactNode[] = [];
  const circles: React.ReactNode[] = [];

  for (let i = 0; i <= coils; i++) {
    const y = yTop + i * step;
    const isLeft = i % 2 === 0;
    const x = isLeft ? xCenter - rCoil : xCenter + rCoil;
    if (i < coils) {
      const xNext = isLeft ? xCenter + rCoil : xCenter - rCoil;
      const yNext = y + step;
      lines.push(
        <line
          key={`l-${i}`}
          x1={x}
          y1={y}
          x2={xNext}
          y2={yNext}
          stroke="#94a3b8"
          strokeWidth={2.2}
        />
      );
    }
    circles.push(
      <circle
        key={`c-${i}`}
        cx={x}
        cy={y}
        r={rWire}
        fill="#334155"
        stroke="#e2e8f0"
        strokeWidth={1.4}
      />
    );
  }

  // Diagrama triangular F x L (DIN 2095 Fig. 1)
  const xTri = 250;
  const wTri = 115;
  const yLc = yBot - (g.Lc_mm / Math.max(g.L0_mm, 1)) * h;
  const yLn = yBot - (g.Ln_mm / Math.max(g.L0_mm, 1)) * h;
  const yL1 = yBot - (res.pontos.P1.L_mm / Math.max(g.L0_mm, 1)) * h;
  const yL2 = yBot - (res.pontos.P2.L_mm / Math.max(g.L0_mm, 1)) * h;
  const fBl = Math.max(res.pontos.Pbl.F_N, 1);
  const xF1 = xTri + (res.pontos.P1.F_N / fBl) * wTri;
  const xF2 = xTri + (res.pontos.P2.F_N / fBl) * wTri;
  const xFn = xTri + (res.pontos.Pn.F_N / fBl) * wTri;
  const minGapPx = 14;
  const pertoF2Sn = Math.abs(yLn - yL2) < minGapPx;
  const yLabelF2 = pertoF2Sn ? Math.min(yL2, yLn) - 4 : yL2 + 4;
  const yLabelSn = pertoF2Sn ? Math.max(yL2, yLn) + 12 : yLn + 4;

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <div className="mb-2 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
        <span className="font-semibold text-slate-800 dark:text-slate-200">
          Desenho Técnico Cotado — {retificada ? "DIN 2095 Fig. 1 (Retificada)" : "DIN 2095 Fig. 2 (Sem Retífica)"}
        </span>
        <span>
          n = {g.n} | nt = {g.nt} | w = {g.w}
        </span>
      </div>
      <svg viewBox="0 0 640 270" className="h-auto w-full">
        {/* Eixo de simetria */}
        <line x1={xCenter} y1={16} x2={xCenter} y2={236} stroke="#475569" strokeDasharray="6 4" strokeWidth={1} />
        {/* Planos retificados */}
        {retificada && (
          <>
            <line x1={xCenter - rCoil - 16} y1={yTop - rWire} x2={xCenter + rCoil + 16} y2={yTop - rWire} stroke="#38bdf8" strokeWidth={2.2} />
            <line x1={xCenter - rCoil - 16} y1={yBot + rWire} x2={xCenter + rCoil + 16} y2={yBot + rWire} stroke="#38bdf8" strokeWidth={2.2} />
          </>
        )}
        {lines}
        {circles}

        {/* Cotas de diâmetro */}
        <text x={xCenter} y={252} textAnchor="middle" fill="#cbd5e1" fontSize="11">
          De = {g.De_mm} mm | Dm = {g.D_mm} mm | Di = {g.Di_mm} mm | Ød = {g.d_mm} mm
        </text>

        {/* Triângulo F x L */}
        <line x1={xTri} y1={yTop} x2={xTri} y2={yBot} stroke="#64748b" strokeWidth={1.5} />
        <line x1={xTri} y1={yTop} x2={xTri + wTri} y2={yLc} stroke="#38bdf8" strokeWidth={2.2} />
        <line x1={xTri} y1={yLc} x2={xTri + wTri} y2={yLc} stroke="#ef4444" strokeDasharray="4 3" strokeWidth={1.2} />

        {/* Cotas verticais s1 e s2 a partir de L0 */}
        {res.pontos.P1.s_mm > 0 && (
          <>
            <line x1={xTri - 14} y1={yTop} x2={xTri - 14} y2={yL1} stroke="#38bdf8" strokeWidth={1.4} />
            <line x1={xTri - 18} y1={yTop} x2={xTri - 10} y2={yTop} stroke="#38bdf8" strokeWidth={1.2} />
            <line x1={xTri - 18} y1={yL1} x2={xTri - 10} y2={yL1} stroke="#38bdf8" strokeWidth={1.2} />
            <text x={xTri - 20} y={(yTop + yL1) / 2 + 3} textAnchor="end" fill="#0284c7" fontSize="9.5" fontWeight="600">
              s1={res.pontos.P1.s_mm}
            </text>
          </>
        )}
        {res.pontos.P2.s_mm > 0 && (
          <>
            <line x1={xTri - 34} y1={yTop} x2={xTri - 34} y2={yL2} stroke="#22c55e" strokeWidth={1.4} />
            <line x1={xTri - 38} y1={yTop} x2={xTri - 30} y2={yTop} stroke="#22c55e" strokeWidth={1.2} />
            <line x1={xTri - 38} y1={yL2} x2={xTri - 30} y2={yL2} stroke="#22c55e" strokeWidth={1.2} />
            <text x={xTri - 40} y={(yTop + yL2) / 2 + 3} textAnchor="end" fill="#16a34a" fontSize="9.5" fontWeight="600">
              s2={res.pontos.P2.s_mm}
            </text>
          </>
        )}

        {/* F1, F2 e Fn */}
        {res.pontos.P1.s_mm > 0 && (
          <>
            <line x1={xTri} y1={yL1} x2={xF1} y2={yL1} stroke="#38bdf8" strokeWidth={1.8} />
            <text x={xF1 + 5} y={yL1 + 3} fill="#0284c7" fontSize="10">
              F1={res.pontos.P1.F_N} N (L1={res.pontos.P1.L_mm}, s1={res.pontos.P1.s_mm})
            </text>
          </>
        )}
        <line x1={xTri} y1={yL2} x2={xF2} y2={yL2} stroke="#22c55e" strokeWidth={2} />
        <text x={xF2 + 5} y={yLabelF2} fill="#16a34a" fontSize="10">
          F2={res.pontos.P2.F_N} N (L2={res.pontos.P2.L_mm}, s2={res.pontos.P2.s_mm})
        </text>
        <line x1={xTri} y1={yLn} x2={xFn} y2={yLn} stroke="#f59e0b" strokeWidth={1.8} />
        <text x={xFn + 5} y={yLabelSn} fill="#fbbf24" fontSize="10">
          Fn={res.pontos.Pn.F_N} N (Ln={g.Ln_mm.toFixed(2)}, sn={g.sn_mm.toFixed(2)})
        </text>
        <text x={xTri + 4} y={yTop - 6} fill="#94a3b8" fontSize="10.5">
          L0 = {g.L0_mm} mm
        </text>
        <text x={xTri + 4} y={yLc + 14} fill="#f87171" fontSize="10">
          Lbl (Lc) = {g.Lc_mm.toFixed(2)} mm (Sa = {g.Sa_mm.toFixed(2)} mm)
        </text>

        {/* Vista de topo (270°) */}
        <g transform="translate(565, 125)">
          <circle cx={0} cy={0} r={42} fill="none" stroke="#94a3b8" strokeWidth={1.5} />
          <circle cx={0} cy={0} r={28} fill="none" stroke="#94a3b8" strokeWidth={1.5} />
          {retificada && (
            <path d="M 35 0 A 35 35 0 1 1 0 -35" fill="none" stroke="#38bdf8" strokeWidth={3.5} />
          )}
          <text x={0} y={-52} textAnchor="middle" fill="#cbd5e1" fontSize="10.5">
            Vista de Topo
          </text>
          <text x={0} y={58} textAnchor="middle" fill="#38bdf8" fontSize="9.5">
            {retificada ? "Apoio 270° (+60°/-0°)" : "Sem retífica"}
          </text>
        </g>
      </svg>
    </div>
  );
}

export function EndTypeReferenceSvg({ selected }: { selected: TipoExtremidade }) {
  const isFig1 = selected === "fechada_retificada";
  return (
    <div className="mt-2 grid grid-cols-2 gap-2">
      {[
        {
          id: "fig1",
          active: isFig1,
          title: "Fig. 1 — Retificada",
          formula: "Lc ≤ nt · dmax",
          ret: true,
        },
        {
          id: "fig2",
          active: !isFig1,
          title: "Fig. 2 — Sem retífica",
          formula: "Lc ≤ (nt + 1,5) · dmax",
          ret: false,
        },
      ].map((item) => (
        <div
          key={item.id}
          className={`rounded-md border p-2 text-center transition ${
            item.active
              ? "border-[#00579D] bg-sky-50 text-[#00579D] dark:border-sky-500 dark:bg-sky-950/40 dark:text-sky-200"
              : "border-slate-200 bg-white text-slate-500 dark:border-slate-800 dark:bg-slate-900/50 dark:text-slate-400"
          }`}
        >
          <div className="text-[11px] font-semibold">{item.title}</div>
          <svg viewBox="0 0 80 54" className="mx-auto my-1 h-12 w-20">
            {item.ret && (
              <>
                <line x1={16} y1={8} x2={64} y2={8} stroke="#38bdf8" strokeWidth={2} />
                <line x1={16} y1={46} x2={64} y2={46} stroke="#38bdf8" strokeWidth={2} />
              </>
            )}
            <line x1={24} y1={12} x2={56} y2={22} stroke="#cbd5e1" strokeWidth={2} />
            <line x1={56} y1={22} x2={24} y2={32} stroke="#cbd5e1" strokeWidth={2} />
            <line x1={24} y1={32} x2={56} y2={42} stroke="#cbd5e1" strokeWidth={2} />
            <circle cx={24} cy={12} r={3.5} fill="#475569" stroke="#e2e8f0" />
            <circle cx={56} cy={22} r={3.5} fill="#475569" stroke="#e2e8f0" />
            <circle cx={24} cy={32} r={3.5} fill="#475569" stroke="#e2e8f0" />
            <circle cx={56} cy={42} r={3.5} fill="#475569" stroke="#e2e8f0" />
          </svg>
          <div className="text-[10px] font-mono">{item.formula}</div>
        </div>
      ))}
    </div>
  );
}

export function TensionDrawingSvg({
  d,
  D,
  n,
  L0,
  s,
  F0,
  Fmax,
  R,
  w,
}: {
  d: number;
  D: number;
  n: number;
  L0: number;
  s: number;
  F0: number;
  Fmax: number;
  R: number;
  w: number;
}) {
  const De = Math.round((D + d) * 100) / 100;
  const Di = Math.round((D - d) * 100) / 100;
  const Lmax = Math.round((L0 + s) * 100) / 100;
  const coils = Math.max(5, Math.min(Math.round(n), 12));
  const xCenter = 150;
  const yHookTop = 42;
  const yCoilTop = 74;
  const yCoilBot = 178;
  const yHookBot = 210;
  const rCoil = 40;
  const rWire = Math.max(4, Math.min(8, (d / Math.max(D, 1)) * 55));
  const step = (yCoilBot - yCoilTop) / coils;

  const lines: React.ReactNode[] = [];
  const circles: React.ReactNode[] = [];
  for (let i = 0; i <= coils; i++) {
    const y = yCoilTop + i * step;
    const isLeft = i % 2 === 0;
    const x = isLeft ? xCenter - rCoil : xCenter + rCoil;
    if (i < coils) {
      const xNext = isLeft ? xCenter + rCoil : xCenter - rCoil;
      lines.push(
        <line key={`tl-${i}`} x1={x} y1={y} x2={xNext} y2={y + step} stroke="#94a3b8" strokeWidth={2.2} />
      );
    }
    circles.push(
      <circle key={`tc-${i}`} cx={x} cy={y} r={rWire} fill="#334155" stroke="#cbd5e1" strokeWidth={1.3} />
    );
  }

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <div className="mb-2 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
        <span className="font-semibold text-slate-800 dark:text-slate-200">
          Desenho Técnico Cotado — Tração (EN 13906-2 / DIN 2097)
        </span>
        <span>
          n = {n} | w = {w}
        </span>
      </div>
      <svg viewBox="0 0 560 255" className="h-auto w-full">
        {/* Eixo */}
        <line x1={xCenter} y1={14} x2={xCenter} y2={236} stroke="#64748b" strokeDasharray="6 4" strokeWidth={1} />
        {/* Ganchos (olhais) */}
        <circle cx={xCenter} cy={yHookTop + 14} r={18} fill="none" stroke="#38bdf8" strokeWidth={2.6} />
        <circle cx={xCenter} cy={yHookBot - 14} r={18} fill="none" stroke="#38bdf8" strokeWidth={2.6} />
        {lines}
        {circles}

        {/* Cota L0 */}
        <line x1={xCenter + rCoil + 34} y1={yHookTop - 4} x2={xCenter + rCoil + 34} y2={yHookBot + 4} stroke="#38bdf8" strokeWidth={1.4} />
        <line x1={xCenter + 18} y1={yHookTop - 4} x2={xCenter + rCoil + 40} y2={yHookTop - 4} stroke="#38bdf8" strokeDasharray="3 3" strokeWidth={1} />
        <line x1={xCenter + 18} y1={yHookBot + 4} x2={xCenter + rCoil + 40} y2={yHookBot + 4} stroke="#38bdf8" strokeDasharray="3 3" strokeWidth={1} />
        <text x={xCenter + rCoil + 42} y={(yHookTop + yHookBot) / 2 + 4} fill="#0284c7" fontSize="11" fontWeight="600">
          L0 = {L0} mm
        </text>

        {/* Quadro de cotas / operação */}
        <rect x={320} y={32} width={220} height={180} rx={6} fill="rgba(15,23,42,0.06)" stroke="#64748b" strokeOpacity={0.35} />
        <text x={336} y={56} fill="#0284c7" fontSize="12" fontWeight="700">
          Parâmetros Principais
        </text>
        <text x={336} y={78} fill="#64748b" fontSize="11">Ød = {d} mm | Dm = {D} mm</text>
        <text x={336} y={98} fill="#64748b" fontSize="11">De = {De} mm | Di = {Di} mm</text>
        <text x={336} y={118} fill="#64748b" fontSize="11">L0 = {L0} mm | Lmax = {Lmax} mm</text>
        <text x={336} y={138} fill="#64748b" fontSize="11">Curso s = {s} mm</text>
        <text x={336} y={160} fill="#16a34a" fontSize="11" fontWeight="600">Pré-tensão F0 = {F0} N</text>
        <text x={336} y={180} fill="#0284c7" fontSize="11" fontWeight="600">Força máx. Fmax = {Fmax} N</text>
        <text x={336} y={200} fill="#64748b" fontSize="11">Rigidez R = {R} N/mm</text>

        <text x={xCenter} y={244} textAnchor="middle" fill="#64748b" fontSize="10.5">
          De = {De} mm | Dm = {D} mm | Ød = {d} mm
        </text>
      </svg>
    </div>
  );
}

export function TorsionDrawingSvg({
  d,
  D,
  n,
  anguloGraus,
  bracoMm,
  momentoNmm,
  forcaBracoN,
  Rgrau,
  w,
}: {
  d: number;
  D: number;
  n: number;
  anguloGraus: number;
  bracoMm: number;
  momentoNmm: number;
  forcaBracoN: number;
  Rgrau: number;
  w: number;
}) {
  const De = Math.round((D + d) * 100) / 100;
  const Di = Math.round((D - d) * 100) / 100;
  const coils = Math.max(4, Math.min(Math.round(n), 10));
  const xCenter = 125;
  const yTop = 58;
  const yBot = 186;
  const rCoil = 36;
  const rWire = Math.max(4, Math.min(7.5, (d / Math.max(D, 1)) * 50));
  const step = (yBot - yTop) / coils;

  const lines: React.ReactNode[] = [];
  const circles: React.ReactNode[] = [];
  for (let i = 0; i <= coils; i++) {
    const y = yTop + i * step;
    const isLeft = i % 2 === 0;
    const x = isLeft ? xCenter - rCoil : xCenter + rCoil;
    if (i < coils) {
      const xNext = isLeft ? xCenter + rCoil : xCenter - rCoil;
      lines.push(<line key={`orl-${i}`} x1={x} y1={y} x2={xNext} y2={y + step} stroke="#94a3b8" strokeWidth={2.2} />);
    }
    circles.push(<circle key={`orc-${i}`} cx={x} cy={y} r={rWire} fill="#334155" stroke="#cbd5e1" strokeWidth={1.3} />);
  }

  // Vista de topo com ângulo α
  const cxTop = 315;
  const cyTop = 122;
  const rad = (Math.min(Math.max(anguloGraus, 10), 150) * Math.PI) / 180;
  const armLen = 68;
  const xArm2 = cxTop + armLen * Math.cos(-rad);
  const yArm2 = cyTop + armLen * Math.sin(-rad);

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <div className="mb-2 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
        <span className="font-semibold text-slate-800 dark:text-slate-200">
          Desenho Técnico Cotado — Torção (EN 13906-3 / DIN 2088)
        </span>
        <span>
          n = {n} | w = {w}
        </span>
      </div>
      <svg viewBox="0 0 560 250" className="h-auto w-full">
        {/* Vista frontal */}
        <line x1={xCenter} y1={24} x2={xCenter} y2={220} stroke="#64748b" strokeDasharray="6 4" strokeWidth={1} />
        {/* Pernas */}
        <line x1={xCenter - rCoil} y1={yTop} x2={xCenter - rCoil - 46} y2={yTop} stroke="#38bdf8" strokeWidth={3} />
        <line x1={xCenter + rCoil} y1={yBot} x2={xCenter + rCoil + 46} y2={yBot} stroke="#38bdf8" strokeWidth={3} />
        {lines}
        {circles}
        <text x={xCenter} y={236} textAnchor="middle" fill="#64748b" fontSize="10.5">
          De = {De} | Dm = {D} | Di = {Di} | Ød = {d} mm
        </text>

        {/* Vista de topo / deflexão angular */}
        <circle cx={cxTop} cy={cyTop} r={34} fill="none" stroke="#94a3b8" strokeWidth={3} />
        <circle cx={cxTop} cy={cyTop} r={26} fill="none" stroke="#64748b" strokeDasharray="4 3" strokeWidth={1} />
        <line x1={cxTop} y1={cyTop} x2={cxTop + armLen} y2={cyTop} stroke="#38bdf8" strokeWidth={2.5} />
        <line x1={cxTop} y1={cyTop} x2={xArm2} y2={yArm2} stroke="#f59e0b" strokeWidth={2.5} />
        <text x={cxTop + 44} y={cyTop - 16} fill="#d97706" fontSize="11" fontWeight="700">
          α = {anguloGraus}°
        </text>
        <text x={cxTop} y={196} textAnchor="middle" fill="#64748b" fontSize="10.5">
          Braço = {bracoMm} mm
        </text>

        {/* Resumo */}
        <rect x={402} y={40} width={148} height={154} rx={6} fill="rgba(15,23,42,0.06)" stroke="#64748b" strokeOpacity={0.35} />
        <text x={414} y={64} fill="#0284c7" fontSize="11.5" fontWeight="700">
          Esforços
        </text>
        <text x={414} y={88} fill="#64748b" fontSize="10.5">R = {Rgrau} N·mm/°</text>
        <text x={414} y={110} fill="#0284c7" fontSize="10.5" fontWeight="600">M = {momentoNmm} N·mm</text>
        <text x={414} y={132} fill="#16a34a" fontSize="10.5" fontWeight="600">F = {forcaBracoN} N</text>
        <text x={414} y={154} fill="#64748b" fontSize="10.5">α = {anguloGraus}°</text>
        <text x={414} y={176} fill="#64748b" fontSize="10.5">Braço = {bracoMm} mm</text>
      </svg>
    </div>
  );
}

export function gerarSvgEmpilhamentoPrato(
  De: number,
  Di: number,
  t: number,
  h0: number,
  serie: number,
  paralelo: number,
  larguraPx = 540,
  exportarComFundoBranco = false
): { svgString: string; width: number; height: number } {
  const sCount = Math.max(1, Math.min(20, Math.round(serie)));
  const pCount = Math.max(1, Math.min(10, Math.round(paralelo)));

  const padX = 110;
  const padY = 52;
  const escala = (larguraPx - 2 * padX) / Math.max(De, 1);

  const rExt = (De / 2) * escala;
  const rInt = Math.min((Di / 2) * escala, rExt - 12);
  const cx = larguraPx / 2;

  const tPx = Math.max(t * escala, 6);
  const h0Px = Math.max(h0 * escala, 10);
  const gapSeriePx = 4;

  const alturaPilha = sCount * (h0Px + (pCount - 1) * tPx + tPx) + (sCount - 1) * gapSeriePx;
  const alturaPx = Math.round(alturaPilha + 2 * padY + 26);

  const poligonoPrato = (yBase: number, apontaCima: boolean, corFill: string) => {
    const yExtB = apontaCima ? yBase : yBase - h0Px;
    const yExtT = yExtB - tPx;
    const yIntB = apontaCima ? yBase - h0Px : yBase;
    const yIntT = yIntB - tPx;

    const ptsEsq = `${(cx - rExt).toFixed(1)},${yExtB.toFixed(1)} ${(cx - rInt).toFixed(1)},${yIntB.toFixed(1)} ${(cx - rInt).toFixed(1)},${yIntT.toFixed(1)} ${(cx - rExt).toFixed(1)},${yExtT.toFixed(1)}`;
    const ptsDir = `${(cx + rExt).toFixed(1)},${yExtB.toFixed(1)} ${(cx + rInt).toFixed(1)},${yIntB.toFixed(1)} ${(cx + rInt).toFixed(1)},${yIntT.toFixed(1)} ${(cx + rExt).toFixed(1)},${yExtT.toFixed(1)}`;

    return `<polygon points="${ptsEsq}" fill="${corFill}" stroke="#0284C7" stroke-width="1.4" /><polygon points="${ptsDir}" fill="${corFill}" stroke="#0284C7" stroke-width="1.4" />`;
  };

  const pratosSvg: string[] = [];
  let yCursor = padY + alturaPilha;
  const cores = ["rgba(56,189,248,0.45)", "rgba(125,211,252,0.35)"];

  for (let sIdx = 0; sIdx < sCount; sIdx++) {
    const apontaCima = sIdx % 2 === 0;
    const cor = cores[sIdx % 2];
    for (let pIdx = 0; pIdx < pCount; pIdx++) {
      pratosSvg.push(poligonoPrato(yCursor - pIdx * tPx, apontaCima, cor));
    }
    yCursor -= h0Px + pCount * tPx + gapSeriePx;
  }

  const yTopo = padY;
  const yBaseTotal = padY + alturaPilha;
  const l0Unit = Math.round((h0 + t) * 100) / 100;
  const l0Total = Math.round(sCount * (h0 + pCount * t) * 100) / 100;
  const bgStyle = exportarComFundoBranco ? ' style="background:#FFFFFF;"' : "";
  const titleFill = exportarComFundoBranco ? "#1E293B" : "currentColor";
  const subFill = exportarComFundoBranco ? "#475569" : "#94A3B8";
  const plateStroke = exportarComFundoBranco ? "#334155" : "#94A3B8";

  const svgString = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${larguraPx} ${alturaPx}" class="h-auto w-full max-w-[540px]"${bgStyle}>
  <line x1="${cx.toFixed(1)}" y1="${(yTopo - 18).toFixed(1)}" x2="${cx.toFixed(1)}" y2="${(yBaseTotal + 18).toFixed(1)}" stroke="#64748B" stroke-width="1.1" stroke-dasharray="6,4" />
  <line x1="${(cx - rExt - 16).toFixed(1)}" y1="${(yBaseTotal + 1).toFixed(1)}" x2="${(cx + rExt + 16).toFixed(1)}" y2="${(yBaseTotal + 1).toFixed(1)}" stroke="${plateStroke}" stroke-width="2.2" />
  <line x1="${(cx - rExt - 16).toFixed(1)}" y1="${(yTopo - 1).toFixed(1)}" x2="${(cx + rExt + 16).toFixed(1)}" y2="${(yTopo - 1).toFixed(1)}" stroke="${plateStroke}" stroke-width="2.2" />
  ${pratosSvg.join("\n  ")}
  <line x1="${(cx - rInt).toFixed(1)}" y1="${(yTopo - 18).toFixed(1)}" x2="${(cx + rInt).toFixed(1)}" y2="${(yTopo - 18).toFixed(1)}" stroke="#38BDF8" stroke-width="1.2" />
  <text x="${cx.toFixed(1)}" y="${(yTopo - 24).toFixed(1)}" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0284C7" font-weight="bold">Di = ${Di} mm</text>
  <line x1="${(cx - rExt).toFixed(1)}" y1="${(yBaseTotal + 22).toFixed(1)}" x2="${(cx + rExt).toFixed(1)}" y2="${(yBaseTotal + 22).toFixed(1)}" stroke="#38BDF8" stroke-width="1.2" />
  <text x="${cx.toFixed(1)}" y="${(yBaseTotal + 37).toFixed(1)}" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0284C7" font-weight="bold">De = ${De} mm</text>
  <line x1="${(cx + rExt + 24).toFixed(1)}" y1="${yTopo.toFixed(1)}" x2="${(cx + rExt + 24).toFixed(1)}" y2="${yBaseTotal.toFixed(1)}" stroke="#F59E0B" stroke-width="1.2" />
  <line x1="${(cx + rExt + 19).toFixed(1)}" y1="${yTopo.toFixed(1)}" x2="${(cx + rExt + 29).toFixed(1)}" y2="${yTopo.toFixed(1)}" stroke="#F59E0B" stroke-width="1.2" />
  <line x1="${(cx + rExt + 19).toFixed(1)}" y1="${yBaseTotal.toFixed(1)}" x2="${(cx + rExt + 29).toFixed(1)}" y2="${yBaseTotal.toFixed(1)}" stroke="#F59E0B" stroke-width="1.2" />
  <text x="${(cx + rExt + 32).toFixed(1)}" y="${((yTopo + yBaseTotal) / 2 + 4).toFixed(1)}" font-family="sans-serif" font-size="11" fill="#F59E0B" font-weight="bold">L0 = ${l0Total} mm</text>
  <text x="14" y="22" font-family="sans-serif" font-size="12" fill="${titleFill}" font-weight="bold">${sCount}S × ${pCount}P (${sCount * pCount} pratos)</text>
  <text x="14" y="38" font-family="sans-serif" font-size="10.5" fill="${subFill}">l0 unit. = ${l0Unit} mm | t = ${t} mm | h0 = ${h0} mm</text>
</svg>`;

  return { svgString, width: larguraPx, height: alturaPx };
}

export function DiscSpringDrawingSvg({
  De,
  Di,
  t,
  h0,
  s,
  serieEmp,
  paraleloEmp,
  serieNorma,
  Fconjunto,
}: {
  De: number;
  Di: number;
  t: number;
  h0: number;
  s: number;
  serieEmp: number;
  paraleloEmp: number;
  serieNorma: string;
  Fconjunto: number;
}) {
  const sCount = Math.max(1, Math.min(20, Math.round(serieEmp)));
  const pCount = Math.max(1, Math.min(10, Math.round(paraleloEmp)));
  const { svgString } = gerarSvgEmpilhamentoPrato(De, Di, t, h0, sCount, pCount, 540, false);

  const handleDownload = () => {
    const { svgString: exportSvg } = gerarSvgEmpilhamentoPrato(De, Di, t, h0, sCount, pCount, 540, true);
    const blob = new Blob([exportSvg], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `mola_prato_${sCount}S_${pCount}P.svg`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
        <span className="font-semibold text-slate-800 dark:text-slate-200">
          Desenho Técnico do Empilhamento — Mola Prato (DIN 2092 / Série {serieNorma})
        </span>
        <div className="flex items-center gap-2">
          <span>
            {sCount}S × {pCount}P | s = {s} mm | F = {Fconjunto} N
          </span>
          <button
            type="button"
            onClick={handleDownload}
            className="rounded border border-slate-300 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            Baixar SVG
          </button>
        </div>
      </div>
      <div
        className="flex justify-center overflow-auto rounded border border-slate-200 bg-slate-50/50 p-2 text-slate-800 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-200"
        dangerouslySetInnerHTML={{ __html: svgString }}
      />
    </div>
  );
}
