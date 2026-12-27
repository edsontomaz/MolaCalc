"use client";

import React, { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Layers, Menu, Moon, MoveHorizontal, Printer, RotateCw, Sliders, Sparkles, Sun } from "lucide-react";
import { BANCO_MATERIAIS, sugerirMateriaisParaTemperatura } from "@/lib/springs/materials";
import {
  calcularCompressao,
  calcularPrato,
  calcularTorcao,
  calcularTracao,
  ClasseToleranciaFio,
  GrauDIN2095,
  RegimeCarga,
  SerieMolaPrato,
  TipoExtremidade,
  TipoFabricacao,
  verificarLimiteTermico,
} from "@/lib/springs/engine";
import {
  OtimizacaoOutput,
  OtimizacaoPratoOutput,
  OtimizacaoTorcaoOutput,
  OtimizacaoTracaoOutput,
  otimizarMolaCompressaoTS,
  otimizarMolaPratoTS,
  otimizarMolaTorcaoTS,
  otimizarMolaTracaoTS,
} from "@/lib/springs/optimizer";
import {
  CompressionDrawingSvg,
  DiscSpringDrawingSvg,
  EndTypeReferenceSvg,
  TensionDrawingSvg,
  TorsionDrawingSvg,
} from "@/components/SpringDrawingSvg";
import { CompressionCharts, DiscSpringChart, TensionChart, TorsionChart } from "@/components/SpringCharts";

type AbaAtiva = "compressao" | "tracao" | "torcao" | "prato" | "otimizacao";

const HELP_CAMPOS = {
  material: "Liga metálica da mola. Define G(T), E(T), densidade e o limite térmico de referência.",
  temperatura: "Temperatura de operação em °C. Reduz G(T) e calcula a dilatação térmica De/Di. Bloqueia a aprovação se ultrapassar o limite do material.",
  d: "Diâmetro nominal do fio ou barra (mm). Quanto maior, maior a rigidez R.",
  Dm: "Diâmetro médio das espiras (mm): Dm = (De + Di) / 2. Define o índice w = Dm / d.",
  n: "Número de espiras ativas (que efetivamente trabalham/fletem na carga).",
  nt: "Número total de espiras. Deixe 0 para cálculo automático conforme o tipo de extremidade.",
  L0: "Comprimento livre da mola (sem carga aplicada), em mm.",
  fs: "Fator de segurança alvo aplicado na verificação da tensão admissível.",
  L1: "Altura da mola na pré-carga P1 (L1 = L0 − s1).",
  s1: "Deflexão na pré-carga P1 (s1 = L0 − L1).",
  L2: "Altura da mola na carga máxima de trabalho P2 (L2 = L0 − s2).",
  s2: "Deflexão na carga máxima de trabalho P2 (s2 = L0 − L2).",
  cursoUtil: "Diferença de curso entre os pontos P1 e P2 (s2 − s1).",
  cursoOpH: "Curso de operação adicional a partir da pré-carga (s_op = s1 + h). Usado para checar proximidade do bloco (Lbl / Lc).",
  grau: "Grau de tolerância DIN 2095: 1 = alta precisão (Q=0,63), 2 = padrão (Q=1,00), 3 = amplo (Q=1,60).",
  regime: "Estático (carga constante / poucos ciclos) ou dinâmico (ciclos repetidos / fadiga).",
  fabricacao: "Enrolada a frio (EN 10270) ou a quente (EN 10089). Altera o critério de tensão em bloco (τc_zul).",
  tolFio: "Classe de tolerância do diâmetro do fio usada para calcular d_max e o comprimento sólido Lc.",
  extremidade: "Define se as pontas são retificadas (Fig. 1) ou sem retífica (Fig. 2), alterando nt e Lc.",

  // Tração (EN 13906-2)
  trF0: "Pré-tensão inicial entre espiras fechadas (N), antes de a mola começar a abrir.",
  trS: "Alongamento (curso de trabalho) da mola a partir de L0 (mm).",

  // Torção (EN 13906-3)
  toAng: "Ângulo de trabalho/deflexão angular em graus (°).",
  toBraco: "Comprimento do braço de alavanca onde a força é aplicada (mm).",

  // Mola Prato (DIN 2092 / DIN 2093)
  prDe: "Diâmetro externo do prato (mm).",
  prDi: "Diâmetro interno (furo) do prato (mm).",
  prT: "Espessura da chapa do prato (mm).",
  prH0: "Altura interna cônica livre do prato: h0 = L0 − t (mm).",
  prS: "Deflexão aplicada por prato (mm).",
  prTipoEmp: "Único (1S×1P), Série (soma cursos), Paralelo (soma forças) ou Misto.",
  prSerie: "Quantidade de pratos ou pacotes empilhados em série (multiplica o curso).",
  prPar: "Quantidade de pratos sobrepostos no mesmo sentido em paralelo (multiplica a força).",
  prSerieNorma: "Série construtiva DIN 2093 (A, B ou C), do prato mais rígido para o mais flexível.",

  // Otimização
  optTipo: "Tipo de mola que o otimizador vai dimensionar.",
  optModoComp: "2 pontos trava R = (F2 − F1)/h (EN 13906-1 §5); 1 ponto usa R = F2/s2.",
  optF1: "Força mínima de pré-carga desejada na posição inicial (N).",
  optF2: "Força máxima desejada na posição final (N).",
  optS2: "Deflexão total alvo na força F2 (mm) — usado no modo 1 ponto.",
  optH: "Curso de operação desejado entre F1 e F2 (mm).",
  optTrFmax: "Força máxima de tração desejada no fim do curso (N).",
  optToM: "Torque/momento alvo no ângulo especificado (N·mm).",
  optPrF: "Força total desejada para o conjunto de pratos (N).",
  optPrS: "Curso total desejado para a pilha de pratos (mm).",
  optPrDeMax: "Limite máximo para o diâmetro externo do prato (0 = sem restrição).",
  optObj: "Critério de busca: menor massa ou menor tensão de trabalho.",
};

export default function HomePage() {
  const [aba, setAba] = useState<AbaAtiva>("compressao");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [darkMode, setDarkMode] = useState(false);

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    document.documentElement.classList.toggle("dark", next);
  };

  // --- Estado Aba 1: Compressão ---
  const [nomeProjeto, setNomeProjeto] = useState("Nova Mola");
  const [ambiente, setAmbiente] = useState<"oleo" | "vapor" | "custom">("oleo");
  const [matKey, setMatKey] = useState("EN_10270_1_SH");
  const [tempC, setTempC] = useState(60);
  const [d, setD] = useState(5.0);
  const [D, setDm] = useState(40.0);
  const [n, setN] = useState(6.0);
  const [ntIn, setNtIn] = useState(0.0);
  const [L0, setL0] = useState(90.0);
  const [s1, setS1] = useState(10.0);
  const [s2, setS2] = useState(30.0);
  const [cursoOpH, setCursoOpH] = useState<number>(0);
  const [dMaxManual, setDMaxManual] = useState<number>(0);
  const [saManual, setSaManual] = useState<number>(0);
  const [grau, setGrau] = useState<GrauDIN2095>(2);
  const [regime, setRegime] = useState<RegimeCarga>("estatico");
  const [fsAlvo, setFsAlvo] = useState(1.25);
  const [classeTol, setClasseTol] = useState<ClasseToleranciaFio>("auto");
  const [rmIn, setRmIn] = useState(0);
  const [fabricacao, setFabricacao] = useState<TipoFabricacao>("enrolada_a_frio");
  const [extremidade, setExtremidade] = useState<TipoExtremidade>("fechada_retificada");
  const [dhIn, setDhIn] = useState(0);
  const [ddIn, setDdIn] = useState(0);
  const [fqIn, setFqIn] = useState(0);
  const [vstIn, setVstIn] = useState(0);
  const [shotPeened, setShotPeened] = useState(false);
  const [corrosivo, setCorrosivo] = useState(false);
  const [usarCiclos, setUsarCiclos] = useState(false);
  const [tauMinCiclos, setTauMinCiclos] = useState(150);
  const [tauMaxCiclos, setTauMaxCiclos] = useState(750);
  const [numeroCiclos, setNumeroCiclos] = useState(100000);
  const espectroValido = [tauMinCiclos, tauMaxCiclos, numeroCiclos].every(Number.isFinite) && tauMinCiclos >= 0 && tauMaxCiclos >= tauMinCiclos && numeroCiclos >= 0;

  const handleAmbiente = (amb: "oleo" | "vapor" | "custom") => {
    setAmbiente(amb);
    if (amb === "oleo") {
      setMatKey("EN_10270_1_SH");
      setTempC(60);
    } else if (amb === "vapor") {
      setMatKey("NIMONIC_90");
      setTempC(400);
    } else {
      setTempC(20);
    }
  };

  const [tempsTabelaTexto, setTempsTabelaTexto] = useState<string>("20, 300, 500");

  const inputCompressao = useMemo(
    () => ({
      nomeProjeto,
      materialChave: matKey,
      d,
      D,
      n,
      nt: ntIn > 0 ? ntIn : null,
      L0,
      tempC,
      s1,
      s2,
      fabricacao,
      extremidade,
      regime,
      grauDIN2095: grau,
      assentamentoNu: 0.5,
      fatorSeguranca: fsAlvo,
      classeTolFio: classeTol,
      dMaxOverride: dMaxManual > 0 ? dMaxManual : undefined,
      saOverride: saManual > 0 ? saManual : undefined,
      rmMpa: rmIn > 0 ? rmIn : null,
      dhAlojamentoMm: dhIn > 0 ? dhIn : null,
      ddGuiaMm: ddIn > 0 ? ddIn : null,
      forcaTransversalN: fqIn,
      velocidadeImpactoMs: vstIn,
      shotPeened,
      ambienteCorrosivo: corrosivo,
      espectroCiclos: usarCiclos && espectroValido ? ([[tauMinCiclos, tauMaxCiclos, numeroCiclos]] as Array<[number, number, number]>) : undefined,
    }),
    [
      nomeProjeto, matKey, d, D, n, ntIn, L0, tempC, s1, s2, fabricacao, extremidade,
      dMaxManual, saManual,
      regime, grau, fsAlvo, classeTol, rmIn, dhIn, ddIn, fqIn, vstIn, shotPeened, corrosivo, usarCiclos, espectroValido, tauMinCiclos, tauMaxCiclos, numeroCiclos,
    ]
  );

  const resComp = useMemo(() => calcularCompressao(inputCompressao), [inputCompressao]);

  const materiaisSugeridos = useMemo(
    () =>
      sugerirMateriaisParaTemperatura(
        tempC,
        matKey,
        BANCO_MATERIAIS,
        ambiente === "oleo" ? "OLEO" : ambiente === "vapor" ? "VAPOR" : "LIVRE"
      ),
    [tempC, matKey, ambiente]
  );

  const tempsTabela = useMemo(() => {
    const vals = tempsTabelaTexto
      .split(/[,;\s]+/)
      .map((s) => Number(s.replace(",", ".")))
      .filter((num) => Number.isFinite(num));
    return vals.length > 0 ? vals : [20, 300, 500];
  }, [tempsTabelaTexto]);

  const colunasTemp = useMemo(
    () => tempsTabela.map((t) => ({ temp: t, res: calcularCompressao({ ...inputCompressao, tempC: t }) })),
    [tempsTabela, inputCompressao]
  );

  // --- Estado Abas Tração / Torção / Prato ---
  const [matOutro, setMatOutro] = useState("EN_10270_2_VD");
  const [tempOutro, setTempOutro] = useState(80);
  const [trD, setTrD] = useState(4.0);
  const [trDm, setTrDm] = useState(32.0);
  const [trN, setTrN] = useState(10.0);
  const [trL0, setTrL0] = useState(80.0);
  const [trF0, setTrF0] = useState(50.0);
  const [trS, setTrS] = useState(20.0);

  const [toD, setToD] = useState(3.0);
  const [toDm, setToDm] = useState(24.0);
  const [toN, setToN] = useState(6.0);
  const [toAng, setToAng] = useState(45.0);
  const [toBraco, setToBraco] = useState(30.0);

  const [prDe, setPrDe] = useState(80.0);
  const [prDi, setPrDi] = useState(40.5);
  const [prT, setPrT] = useState(4.0);
  const [prH0, setPrH0] = useState(2.2);
  const [prS, setPrS] = useState(1.5);
  const [prTipoEmp, setPrTipoEmp] = useState<"unico" | "serie" | "paralelo" | "misto">("serie");
  const [prSerie, setPrSerie] = useState(2);
  const [prPar, setPrPar] = useState(1);
  const [prSerieNorma, setPrSerieNorma] = useState<SerieMolaPrato>("B");
  const [simCursoAlvo, setSimCursoAlvo] = useState(3.0);
  const [simMaxSerie, setSimMaxSerie] = useState(6);
  const [simMaxPar, setSimMaxPar] = useState(3);

  const handlePrTipoEmpChange = (novo: "unico" | "serie" | "paralelo" | "misto") => {
    setPrTipoEmp(novo);
    if (novo === "unico") {
      setPrSerie(1);
      setPrPar(1);
    } else if (novo === "serie") {
      setPrSerie((prev) => Math.max(2, prev));
      setPrPar(1);
    } else if (novo === "paralelo") {
      setPrSerie(1);
      setPrPar((prev) => Math.max(2, prev));
    } else {
      setPrSerie((prev) => Math.max(2, prev));
      setPrPar((prev) => Math.max(2, prev));
    }
  };

  const simPratoRows = useMemo(() => {
    const rows: Array<{
      nS: number;
      nP: number;
      arranjo: string;
      totalPratos: number;
      sPrato: number;
      fConj: number;
      sigmaSup: number;
      sigmaInf: number;
      ok: boolean;
    }> = [];
    const maxS = Math.max(1, Math.min(10, Math.round(simMaxSerie)));
    const maxP = Math.max(1, Math.min(6, Math.round(simMaxPar)));
    for (let nS = 1; nS <= maxS; nS++) {
      const sPrato = simCursoAlvo / nS;
      for (let nP = 1; nP <= maxP; nP++) {
        const r = calcularPrato({
          nomeProjeto: "Simulação Prato",
          materialChave: matOutro,
          De: prDe,
          Di: prDi,
          t: prT,
          h0: prH0,
          s: sPrato,
          serieEmp: nS,
          paraleloEmp: nP,
          tempC: tempOutro,
          serieNorma: prSerieNorma,
        });
        const ok = r.alertas.length === 0;
        rows.push({
          nS,
          nP,
          arranjo: `${nS}S × ${nP}P`,
          totalPratos: nS * nP,
          sPrato: Math.round(sPrato * 1000) / 1000,
          fConj: r.F_conjunto_N,
          sigmaSup: r.sigma_superior_MPa,
          sigmaInf: r.sigma_inferior_MPa,
          ok,
        });
      }
    }
    return rows;
  }, [simCursoAlvo, simMaxSerie, simMaxPar, matOutro, prDe, prDi, prT, prH0, tempOutro, prSerieNorma]);

  const resTracao = useMemo(
    () =>
      calcularTracao({
        nomeProjeto: "Mola de Tração",
        materialChave: matOutro,
        d: trD,
        D: trDm,
        n: trN,
        L0: trL0,
        F0: trF0,
        sTrabalho: trS,
        tempC: tempOutro,
      }),
    [matOutro, trD, trDm, trN, trL0, trF0, trS, tempOutro]
  );

  const resTorcao = useMemo(
    () =>
      calcularTorcao({
        nomeProjeto: "Mola de Torção",
        materialChave: matOutro,
        d: toD,
        D: toDm,
        n: toN,
        anguloGraus: toAng,
        bracoMm: toBraco,
        tempC: tempOutro,
      }),
    [matOutro, toD, toDm, toN, toAng, toBraco, tempOutro]
  );

  const resPrato = useMemo(
    () =>
      calcularPrato({
        nomeProjeto: "Mola Prato (Belleville)",
        materialChave: matOutro,
        De: prDe,
        Di: prDi,
        t: prT,
        h0: prH0,
        s: prS,
        serieEmp: prSerie,
        paraleloEmp: prPar,
        tempC: tempOutro,
        serieNorma: prSerieNorma,
      }),
    [matOutro, prDe, prDi, prT, prH0, prS, prSerie, prPar, tempOutro, prSerieNorma]
  );

  // --- Estado Aba: Otimização ---
  const [optTipo, setOptTipo] = useState<"compressao" | "tracao" | "torcao" | "prato">("compressao");
  const [optMat, setOptMat] = useState("NIMONIC_90");
  const [optTemp, setOptTemp] = useState(300);
  const [optModoComp, setOptModoComp] = useState<"1ponto" | "2pontos">("2pontos");
  const [optF1, setOptF1] = useState(300);
  const [optF2, setOptF2] = useState(1000);
  const [optS2, setOptS2] = useState(40);
  const [optH, setOptH] = useState(30);
  const [optObj, setOptObj] = useState<"massa" | "tensao">("massa");
  const [optFs, setOptFs] = useState(1.25);
  const [optBitola, setOptBitola] = useState(true);
  const [optRes, setOptRes] = useState<OtimizacaoOutput | null>(null);

  // Tração
  const [optTrFmax, setOptTrFmax] = useState(250);
  const [optTrS, setOptTrS] = useState(20);
  const [optTrF0, setOptTrF0] = useState(20);
  const [optTrRes, setOptTrRes] = useState<OtimizacaoTracaoOutput | null>(null);

  // Torção
  const [optToM, setOptToM] = useState(1500);
  const [optToAng, setOptToAng] = useState(90);
  const [optToBraco, setOptToBraco] = useState(30);
  const [optToRes, setOptToRes] = useState<OtimizacaoTorcaoOutput | null>(null);

  // Mola Prato
  const [optPrF, setOptPrF] = useState(9000);
  const [optPrS, setOptPrS] = useState(3.0);
  const [optPrDeMax, setOptPrDeMax] = useState(0);
  const [optPrRes, setOptPrRes] = useState<OtimizacaoPratoOutput | null>(null);

  // Validação térmica para Tração / Torção / Mola Prato
  const verifTermicaOutro = useMemo(
    () => verificarLimiteTermico(tempOutro, BANCO_MATERIAIS[matOutro]),
    [tempOutro, matOutro]
  );
  const sugestoesOutro = useMemo(
    () => sugerirMateriaisParaTemperatura(tempOutro, matOutro, BANCO_MATERIAIS, "LIVRE"),
    [tempOutro, matOutro]
  );

  // Validação térmica para Otimização
  const verifTermicaOpt = useMemo(
    () => verificarLimiteTermico(optTemp, BANCO_MATERIAIS[optMat]),
    [optTemp, optMat]
  );
  const sugestoesOpt = useMemo(
    () => sugerirMateriaisParaTemperatura(optTemp, optMat, BANCO_MATERIAIS, "LIVRE"),
    [optTemp, optMat]
  );

  const executarOtimizacao = () => {
    if (verifTermicaOpt.bloqueado) return;
    if (optTipo === "compressao") {
      setOptRes(
        otimizarMolaCompressaoTS({
          materialChave: optMat,
          tempC: optTemp,
          F2Alvo: optF2,
          s2: optS2,
          F1Alvo: optModoComp === "2pontos" ? optF1 : 0,
          cursoOpH: optModoComp === "2pontos" ? optH : 0,
          objetivo: optObj,
          fatorSeguranca: optFs,
          usarBitolaComercial: optBitola,
        })
      );
    } else if (optTipo === "tracao") {
      setOptTrRes(
        otimizarMolaTracaoTS({
          materialChave: optMat,
          tempC: optTemp,
          FmaxAlvoN: optTrFmax,
          sTrabalhoMm: optTrS,
          F0N: optTrF0,
          objetivo: optObj,
          fatorSeguranca: optFs,
          usarBitolaComercial: optBitola,
        })
      );
    } else if (optTipo === "torcao") {
      setOptToRes(
        otimizarMolaTorcaoTS({
          materialChave: optMat,
          tempC: optTemp,
          momentoAlvoNmm: optToM,
          anguloGraus: optToAng,
          bracoMm: optToBraco,
          objetivo: optObj,
          fatorSeguranca: optFs,
          usarBitolaComercial: optBitola,
        })
      );
    } else {
      setOptPrRes(
        otimizarMolaPratoTS({
          materialChave: optMat,
          tempC: optTemp,
          FAlvoN: optPrF,
          sTotalAlvoMm: optPrS,
          DeMaxMm: optPrDeMax > 0 ? optPrDeMax : null,
        })
      );
    }
  };

  const matEntries = Object.values(BANCO_MATERIAIS);

  return (
    <div className="flex min-h-screen flex-col bg-[#e8f0f8] text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Topbar sólida padrão Turbimax-v4 (#00579D) */}
      <header className="no-print sticky top-0 z-30 flex h-[54px] items-center justify-between bg-[#00579D] px-4 text-white shadow-sm">
        <div className="flex items-center gap-3">
          <button
            onClick={() => setSidebarOpen((v) => !v)}
            className="rounded p-1.5 hover:bg-white/15"
            title="Alternar menu lateral"
          >
            <Menu className="h-5 w-5" />
          </button>
          <img
            src="/logo-ELASTIX-br.png"
            alt="ELASTIX"
            className="h-14 w-auto object-contain"
          />
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            className="inline-flex items-center gap-1.5 rounded px-2.5 py-1.5 text-xs font-medium hover:bg-white/15"
            title="Alternar tema claro/escuro"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            <span className="hidden sm:inline">{darkMode ? "Claro" : "Escuro"}</span>
          </button>
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded bg-white/15 px-3 py-1.5 text-xs font-medium hover:bg-white/25"
          >
            <Printer className="h-4 w-4" />
            <span>Imprimir / PDF</span>
          </button>
        </div>
      </header>

      <div className="flex flex-1">
        {/* Sidebar retrátil padrão Turbimax-v4 */}
        <aside
          className={`no-print shrink-0 border-r border-slate-200 bg-white transition-all dark:border-slate-800 dark:bg-slate-900 ${
            sidebarOpen ? "w-56" : "w-14"
          }`}
        >
          <nav className="flex flex-col gap-1 p-2">
            {[
              { id: "compressao", label: "Compressão", icon: Sliders },
              { id: "tracao", label: "Tração", icon: MoveHorizontal },
              { id: "torcao", label: "Torção", icon: RotateCw },
              { id: "prato", label: "Mola Prato", icon: Layers },
              { id: "otimizacao", label: "Otimização", icon: Sparkles },
            ].map((t) => {
              const Icon = t.icon;
              const active = aba === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => setAba(t.id as AbaAtiva)}
                  title={t.label}
                  className={`flex items-center gap-2.5 rounded-md px-2.5 py-2 text-left text-xs font-semibold transition ${
                    active
                      ? "bg-[#00579D] text-white"
                      : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {sidebarOpen && <span className="truncate">{t.label}</span>}
                </button>
              );
            })}
          </nav>
        </aside>

        {/* PageLayout principal */}
        <main className="flex-1 overflow-auto p-4 sm:p-5">
          <div className="mx-auto max-w-7xl rounded-md border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900/70">
            <div className="mb-4 border-b border-slate-200 pb-3 dark:border-slate-800">
              <h1 className="text-lg font-bold text-slate-900 dark:text-white">
                {aba === "compressao"
                  ? "Mola Helicoidal de Compressão"
                  : aba === "tracao"
                    ? "Mola Helicoidal de Tração (EN 13906-2)"
                    : aba === "torcao"
                      ? "Mola Helicoidal de Torção (EN 13906-3)"
                      : aba === "prato"
                        ? "Mola Prato / Belleville (DIN 2092 / DIN 2093)"
                        : "Otimização de Molas com Bitolas Comerciais"}
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                EN 13906-1/2/3 • DIN 2095 / EN 15800 • EN 10218-2 • DIN 2092/2093
              </p>
            </div>
        {/* ================= ABA 1: COMPRESSÃO ================= */}
        {aba === "compressao" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Painel de entradas */}
            <aside className="no-print space-y-4 rounded-md border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/70 lg:col-span-4">
              <div>
                <label className="text-xs text-slate-500 dark:text-slate-400">Nome / código do projeto</label>
                <input
                  value={nomeProjeto}
                  onChange={(e) => setNomeProjeto(e.target.value)}
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>

              <div>
                <label className="text-xs text-slate-400">Ambiente de operação</label>
                <div className="mt-1 grid grid-cols-3 gap-1.5">
                  {[
                    { id: "oleo", label: "Óleo" },
                    { id: "vapor", label: "Vapor" },
                    { id: "custom", label: "Livre" },
                  ].map((a) => (
                    <button
                      key={a.id}
                      onClick={() => handleAmbiente(a.id as "oleo" | "vapor" | "custom")}
                      className={`rounded-md py-1.5 text-xs font-medium ${
                        ambiente === a.id
                          ? "bg-[#00579D] text-white"
                          : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                      }`}
                    >
                      {a.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Material (12 ligas)</span>
                  <FieldHelp text={HELP_CAMPOS.material} label="Material" />
                </label>
                <select
                  value={matKey}
                  onChange={(e) => setMatKey(e.target.value)}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  {matEntries.map((m) => (
                    <option key={m.chave} value={m.chave}>
                      {m.nome}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                  <span className="flex items-center">
                    Temperatura [°C]
                    <FieldHelp text={HELP_CAMPOS.temperatura} label="Temperatura" />
                  </span>
                  <span className="font-mono text-[#00579D] dark:text-sky-400">{tempC} °C</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={550}
                  step={5}
                  value={tempC}
                  onChange={(e) => setTempC(Number(e.target.value))}
                  className="mt-1 w-full accent-sky-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <NumField label="Fio d [mm]" value={d} step={0.5} onChange={setD} help={HELP_CAMPOS.d} />
                <NumField label="Dm [mm]" value={D} step={0.5} onChange={setDm} help={HELP_CAMPOS.Dm} />
                <NumField label="Espiras Ativas n" value={n} step={0.5} onChange={setN} help={HELP_CAMPOS.n} />
                <NumField label="Espiras Totais nt (0=auto)" value={ntIn} step={0.5} onChange={setNtIn} help={HELP_CAMPOS.nt} />
                <NumField label="L0 [mm]" value={L0} step={1} onChange={setL0} help={HELP_CAMPOS.L0} />
                <NumField label="Fator de Segurança (FS)" value={fsAlvo} step={0.05} onChange={setFsAlvo} help={HELP_CAMPOS.fs} />
                <NumField
                  label="L1 [mm] (L0 - s1)"
                  value={Math.round((L0 - s1) * 1000) / 1000}
                  step={1}
                  onChange={(val) => setS1(Math.max(0, Math.round((L0 - val) * 1000) / 1000))}
                  help={HELP_CAMPOS.L1}
                />
                <NumField label="s1 [mm] (L0 - L1)" value={s1} step={1} onChange={setS1} help={HELP_CAMPOS.s1} />
                <NumField
                  label="L2 [mm] (L0 - s2)"
                  value={Math.round((L0 - s2) * 1000) / 1000}
                  step={1}
                  onChange={(val) => setS2(Math.max(0, Math.round((L0 - val) * 1000) / 1000))}
                  help={HELP_CAMPOS.L2}
                />
                <NumField label="s2 [mm] (L0 - L2)" value={s2} step={1} onChange={setS2} help={HELP_CAMPOS.s2} />
                <div className="col-span-2">
                  <NumField
                    label="Curso [mm] (s2 - s1)"
                    value={Math.round((s2 - s1) * 1000) / 1000}
                    step={1}
                    onChange={(hVal) => setS2(Math.max(0, Math.round((s1 + hVal) * 1000) / 1000))}
                    help={HELP_CAMPOS.cursoUtil}
                  />
                </div>
                <div className="col-span-2">
                  <NumField
                    label="Curso de operação h [mm]"
                    value={cursoOpH}
                    step={0.5}
                    onChange={(v) => setCursoOpH(Math.max(0, v))}
                    help={HELP_CAMPOS.cursoOpH}
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                    <span>Grau DIN 2095</span>
                    <FieldHelp text={HELP_CAMPOS.grau} label="Grau DIN 2095" />
                  </label>
                  <select
                    value={grau}
                    onChange={(e) => setGrau(Number(e.target.value) as GrauDIN2095)}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  >
                    <option value={1}>Grau 1 (Q=0,63)</option>
                    <option value={2}>Grau 2 (Q=1,00)</option>
                    <option value={3}>Grau 3 (Q=1,60)</option>
                  </select>
                </div>
                <div>
                  <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                    <span>Regime</span>
                    <FieldHelp text={HELP_CAMPOS.regime} label="Regime" />
                  </label>
                  <select
                    value={regime}
                    onChange={(e) => setRegime(e.target.value as RegimeCarga)}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  >
                    <option value="estatico">Estático</option>
                    <option value="dinamico">Dinâmico</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                    <span>Fabricação</span>
                    <FieldHelp text={HELP_CAMPOS.fabricacao} label="Fabricação" />
                  </label>
                  <select
                    value={fabricacao}
                    onChange={(e) => setFabricacao(e.target.value as TipoFabricacao)}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  >
                    <option value="enrolada_a_frio">A frio (EN 10270)</option>
                    <option value="enrolada_a_quente">A quente (EN 10089)</option>
                  </select>
                </div>
                <div>
                  <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                    <span>Tol. Fio EN 10218-2</span>
                    <FieldHelp text={HELP_CAMPOS.tolFio} label="Tol. Fio" />
                  </label>
                  <select
                    value={classeTol}
                    onChange={(e) => setClasseTol(e.target.value as ClasseToleranciaFio)}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  >
                    <option value="auto">Auto (EN 10270-2)</option>
                    <option value="DIN_2076_C">DIN 2076 Classe C</option>
                    <option value="T3">T3 (±2,1%)</option>
                    <option value="T4">T4 (±1,5%)</option>
                    <option value="T5">T5 (±1,0%)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Tipo de extremidade</span>
                  <FieldHelp text={HELP_CAMPOS.extremidade} label="Tipo de extremidade" />
                </label>
                <select
                  value={extremidade}
                  onChange={(e) => setExtremidade(e.target.value as TipoExtremidade)}
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  <option value="fechada_retificada">Fechada e retificada (Fig. 1)</option>
                  <option value="fechada_nao_retificada">Fechada sem retífica (Fig. 2)</option>
                </select>
                <EndTypeReferenceSvg selected={extremidade} />
              </div>

              <details className="rounded-md border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-950/60">
                <summary className="cursor-pointer text-xs font-semibold text-[#00579D] dark:text-sky-400">
                  Verificações avançadas (Rm, Dh/Dd, FQ, vSt, Shot-peening)
                </summary>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <NumField label="Rm mín [MPa]" value={rmIn} step={50} onChange={setRmIn} />
                  <NumField label="Furo Dh [mm]" value={dhIn} step={0.5} onChange={setDhIn} />
                  <NumField label="Pino Dd [mm]" value={ddIn} step={0.5} onChange={setDdIn} />
                  <NumField label="Transv. FQ [N]" value={fqIn} step={5} onChange={setFqIn} />
                  <NumField label="Impacto vSt [m/s]" value={vstIn} step={0.5} onChange={setVstIn} />
                  <NumField
                    label="d_max manual [mm] (0=auto)"
                    value={dMaxManual}
                    step={0.01}
                    onChange={(v) => setDMaxManual(Math.max(0, v))}
                  />
                  <NumField
                    label="Folga Sa manual [mm] (0=auto)"
                    value={saManual}
                    step={0.1}
                    onChange={(v) => setSaManual(Math.max(0, v))}
                  />
                </div>
                <div className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={shotPeened} onChange={(e) => setShotPeened(e.target.checked)} />
                    Jateada (Shot-peened ISO 26910-1)
                  </label>
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={corrosivo} onChange={(e) => setCorrosivo(e.target.checked)} />
                    Ambiente corrosivo (§6.8.2)
                  </label>
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={usarCiclos} onChange={(e) => setUsarCiclos(e.target.checked)} />
                    Estimar dano de fadiga para um bloco de ciclos
                  </label>
                  {usarCiclos && <div className="grid grid-cols-2 gap-2">
                    <NumField label="τk mínima [MPa]" value={tauMinCiclos} step={10} onChange={setTauMinCiclos} />
                    <NumField label="τk máxima [MPa]" value={tauMaxCiclos} step={10} onChange={setTauMaxCiclos} />
                    <NumField label="Número de ciclos" value={numeroCiclos} step={1000} onChange={setNumeroCiclos} />
                    {!espectroValido && <p role="alert">Informe valores não negativos e tensão máxima maior ou igual à mínima.</p>}
                  </div>}
                </div>
              </details>
            </aside>

            {/* Painel de resultados */}
            <section className="space-y-4 lg:col-span-8">
              {/* KPIs */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                <KpiCard label="Constante R" value={`${resComp.constantes.R_N_mm} N/mm`} sub={`G(T) = ${resComp.constantes.G_MPa} MPa`} />
                <KpiCard label="Força F2" value={`${resComp.pontos.P2.F_N} N`} sub={`A_F2 = ±${resComp.tolerancias.A_F2_N} N`} />
                <KpiCard
                  label="Curso (s2 - s1)"
                  value={`${Math.round((s2 - s1) * 1000) / 1000} mm`}
                  sub={`s2 - s1 (sn = ${resComp.geometria.sn_mm} mm)`}
                />
                <KpiCard
                  label="Tensão τ2"
                  value={`${resComp.pontos.P2.tau_MPa} MPa`}
                  sub={
                    resComp.verificacaoTermica.bloqueado
                      ? "FS indisponível (T > limite)"
                      : `FS real: ${resComp.fsReal ?? "-"} (alvo ${resComp.fsAlvo})`
                  }
                />
                <KpiCard label="Massa / fₑ" value={`${resComp.massa_kg.toFixed(3)} kg`} sub={`fₑ = ${resComp.frequenciaNaturalHz} Hz`} />
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-700 dark:bg-slate-800">
                  <p className="text-xs text-slate-500 dark:text-slate-400">Comp. mín. admissível (Ln)</p>
                  <p className="text-lg font-semibold text-slate-900 dark:text-slate-100">
                    {resComp.geometria.Ln_mm.toFixed(2)} mm
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Lbl + Sa (Sa = {resComp.geometria.Sa_mm.toFixed(2)} mm)
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-700 dark:bg-slate-800">
                  <p className="text-xs text-slate-500 dark:text-slate-400">Comp. sólido / bloco (Lbl)</p>
                  <p className="text-lg font-semibold text-slate-900 dark:text-slate-100">
                    {resComp.geometria.Lc_mm.toFixed(2)} mm
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Lc (EN 13906-1) • sc = {resComp.geometria.sc_mm.toFixed(2)} mm
                  </p>
                </div>
              </div>

              {cursoOpH > 0 && (() => {
                const sOp = s1 + cursoOpH;
                const lOp = L0 - sOp;
                const fOp = resComp.constantes.R_N_mm * sOp;
                const tauOp = resComp.constantes.R_N_mm > 0 && d > 0 ? (8 * D * fOp) / (Math.PI * Math.pow(d, 3)) : 0;
                const tauKOp = resComp.constantes.k_bergstrasser * tauOp;
                const sn = resComp.geometria.sn_mm;
                const sc = resComp.geometria.sc_mm;
                const Lc = resComp.geometria.Lc_mm;
                const excedeSnOp = sOp > sn;
                const excedeScOp = sOp > sc;
                return (
                  <div
                    className={`rounded-lg border p-3 ${
                      excedeScOp
                        ? "border-red-500/70 bg-red-50 text-red-900 dark:bg-red-950/30 dark:text-red-200"
                        : excedeSnOp
                          ? "border-amber-500/60 bg-amber-50 text-amber-900 dark:bg-amber-950/30 dark:text-amber-200"
                          : "border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-800"
                    }`}
                  >
                    <p className="text-xs opacity-75">Operação (s1 + h)</p>
                    <p className="text-lg font-semibold">{sOp.toFixed(2)} mm</p>
                    <p className="text-xs opacity-75">
                      L_op = {lOp.toFixed(2)} mm • F_op = {fOp.toFixed(1)} N • τk_op = {tauKOp.toFixed(1)} MPa
                    </p>
                    {excedeScOp ? (
                      <p className="mt-1 text-xs font-medium">
                        Crítico: s1 + h ultrapassa sc ({sc.toFixed(2)} mm) — mola em bloco (Lbl = {Lc.toFixed(2)} mm).
                      </p>
                    ) : excedeSnOp ? (
                      <p className="mt-1 text-xs font-medium">
                        Atenção: s1 + h ultrapassa sn ({sn.toFixed(2)} mm).
                      </p>
                    ) : null}
                  </div>
                );
              })()}

              {/* 1. Status de Dimensionamento + 2. Premissas Preliminares (recolhível) */}
              {(() => {
                const sn = resComp.geometria.sn_mm;
                const sc = resComp.geometria.sc_mm;
                const sOp = s1 + cursoOpH;

                const errosCriticos: string[] = [];
                const avisosNormativosCurso: string[] = [];
                const avisosPreliminares: string[] = [...resComp.avisos];
                const verifTermica = resComp.verificacaoTermica;

                // 0. Bloqueio térmico / alerta de baixa temperatura (EN 13906-1 §6.4)
                if (verifTermica.bloqueado && verifTermica.mensagem) {
                  errosCriticos.push(verifTermica.mensagem);
                } else if (verifTermica.status === "ALERTA_BAIXA_TEMP" && verifTermica.mensagem) {
                  avisosNormativosCurso.push(verifTermica.mensagem);
                }
                if (ambiente === "oleo" && tempC > 150) {
                  avisosNormativosCurso.push(
                    `Ambiente "Óleo" com ${tempC} °C está acima da faixa usual de óleos industriais; verifique se o serviço correto é "Vapor" ou "Personalizado".`
                  );
                }

                // 1. Erros críticos físicos (bloco sólido, flambagem e demais alertas do motor)
                if (s2 > sc) {
                  errosCriticos.push(`Curso s2 (${s2.toFixed(2)} mm) atinge/ultrapassa o bloco sc (${sc.toFixed(2)} mm).`);
                }
                if (cursoOpH > 0 && sOp > sc) {
                  errosCriticos.push(`Operação s1 + h (${sOp.toFixed(2)} mm) ultrapassa o bloco sc (${sc.toFixed(2)} mm).`);
                }
                if (!resComp.flambagem.estavel) {
                  errosCriticos.push(`Risco de flambagem: s2 (${s2.toFixed(2)} mm) ≥ sK (${resComp.flambagem.sK_mm} mm).`);
                }
                for (const al of resComp.alertas) {
                  if (al.startsWith("Curso s2=") || al.startsWith("Risco de flambagem:")) continue;
                  errosCriticos.push(al);
                }

                // 2. Avisos normativos de folga mínima Sa (sn < s ≤ sc)
                if (s2 <= sc && s2 > sn) {
                  avisosNormativosCurso.push(
                    `Curso s2 (${s2.toFixed(2)} mm) ultrapassa o limite recomendado sn (${sn.toFixed(2)} mm) da EN 13906-1, restando ${(sc - s2).toFixed(2)} mm até o bloco.`
                  );
                }
                if (cursoOpH > 0 && sOp <= sc && sOp > sn) {
                  avisosNormativosCurso.push(
                    `Operação s1 + h (${sOp.toFixed(2)} mm) ultrapassa sn (${sn.toFixed(2)} mm) pela EN 13906-1.`
                  );
                }

                return (
                  <div className="space-y-2.5">
                    {/* 1. Status de Dimensionamento (sempre visível) */}
                    {errosCriticos.length > 0 ? (
                      <div className="rounded-xl border border-red-500/70 bg-red-50 p-3.5 text-red-950 dark:border-red-500/50 dark:bg-red-950/30 dark:text-red-200">
                        <p className="text-xs font-semibold uppercase tracking-wide text-red-700 dark:text-red-300">
                          Atenção Crítica — Revisar Dimensionamento
                        </p>
                        <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs">
                          {errosCriticos.map((msg, idx) => (
                            <li key={`err-${idx}`}>{msg}</li>
                          ))}
                        </ul>
                        {verifTermica.bloqueado && (
                          <div className="mt-2.5 border-t border-red-300/60 pt-2 dark:border-red-700/60">
                            {materiaisSugeridos.length > 0 ? (
                              <>
                                <p className="mb-1.5 text-[11px] font-medium text-red-800 dark:text-red-300">
                                  Materiais cadastrados compatíveis com {tempC} °C:
                                </p>
                                <div className="flex flex-wrap gap-1.5">
                                  {materiaisSugeridos.map((sug) => (
                                    <button
                                      key={sug.codigo}
                                      type="button"
                                      onClick={() => setMatKey(sug.codigo)}
                                      className="rounded-lg border border-red-400 bg-white px-2.5 py-1 text-[11px] font-medium text-red-900 transition hover:bg-red-100 dark:border-red-600 dark:bg-slate-900 dark:text-red-200 dark:hover:bg-red-900/40"
                                    >
                                      Usar {sug.nome} (até {sug.tempMaxC} °C)
                                    </button>
                                  ))}
                                </div>
                              </>
                            ) : (
                              <p className="text-[11px] text-red-800 dark:text-red-300">
                                Nenhum material cadastrado suporta {tempC} °C. Reduza a temperatura ou cadastre uma liga de alta temperatura com datasheet do fabricante (ex.: Inconel X-750 / 718).
                              </p>
                            )}
                          </div>
                        )}
                      </div>
                    ) : avisosNormativosCurso.length > 0 ? (
                      <div className="rounded-xl border border-amber-500/60 bg-amber-50 p-3.5 text-amber-950 dark:border-amber-500/50 dark:bg-amber-950/30 dark:text-amber-200">
                        <p className="text-xs font-semibold uppercase tracking-wide text-amber-800 dark:text-amber-300">
                          Dimensionamento Viável com Ressalva Normativa (EN 13906-1)
                        </p>
                        <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs">
                          {avisosNormativosCurso.map((msg, idx) => (
                            <li key={`warn-${idx}`}>{msg}</li>
                          ))}
                        </ul>
                      </div>
                    ) : (
                      <div className="rounded-xl border border-emerald-500/60 bg-emerald-50 p-3.5 text-emerald-950 dark:border-emerald-500/50 dark:bg-emerald-950/30 dark:text-emerald-200">
                        <p className="text-xs font-semibold uppercase tracking-wide text-emerald-800 dark:text-emerald-300">
                          Dimensionamento Aprovado (Geometria, Forças, Curso e Flambagem)
                        </p>
                        <p className="mt-1 text-xs opacity-90">
                          Critérios físicos e limites de curso atendidos para a condição simulada.
                        </p>
                      </div>
                    )}

                    {usarCiclos && espectroValido && resComp.palmgrenMiner && (
                      <div className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
                        Dano estimado de Palmgren–Miner: D = <b>{resComp.palmgrenMiner.dano_total_D}</b> — resultado simplificado, requer validação dos dados de fadiga.
                      </div>
                    )}
                    {usarCiclos && !espectroValido && (
                      <p role="alert" className="text-sm text-red-700">
                        Dano não calculado: corrija os dados do bloco de ciclos.
                      </p>
                    )}

                    {/* 2. Premissas Preliminares / Checklist de Cotação e Homologação (recolhido por padrão) */}
                    {avisosPreliminares.length > 0 && (
                      <details className="group rounded-xl border border-slate-200 bg-slate-50/80 p-3 text-slate-700 dark:border-slate-700 dark:bg-slate-800/50 dark:text-slate-300">
                        <summary className="flex cursor-pointer list-none items-center justify-between text-xs font-medium text-slate-700 select-none dark:text-slate-200">
                          <span>
                            Premissas preliminares de projeto ({avisosPreliminares.length} itens para confirmar na cotação / fornecedor)
                          </span>
                          <span className="ml-2 text-[11px] text-slate-500 transition-transform group-open:rotate-180 dark:text-slate-400">
                            ▼
                          </span>
                        </summary>

                        <div className="mt-2.5 border-t border-slate-200 pt-2.5 text-xs dark:border-slate-700">
                          <ul className="list-disc space-y-1.5 pl-4 text-slate-600 dark:text-slate-300">
                            {avisosPreliminares.map((aviso, idx) => (
                              <li key={`prelim-${idx}`}>{aviso}</li>
                            ))}
                          </ul>
                          <p className="mt-2.5 rounded-lg bg-white/80 p-2 text-[11px] text-slate-500 dark:bg-slate-900/60 dark:text-slate-400">
                            <strong>Dica para emissão de desenho:</strong> especifique na nota técnica a norma do fio (ex.: DIN 2076 C / EN 10218-2), o grau de tolerância (DIN 2095), a pré-acomodação a bloco (<em>presetting</em>) e o regime de trabalho para validação do fabricante.
                          </p>
                        </div>
                      </details>
                    )}
                  </div>
                );
              })()}

              {/* Resumo normativo */}
              <div className="rounded-md border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs text-slate-700 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300">
                Fio estimado <b>{resComp.toleranciaFio.classe}</b> (d_max = <b>{resComp.toleranciaFio.d_max_mm} mm</b>) •{" "}
                A_L0 = <b>±{resComp.tolerancias.A_L0_mm} mm</b> •{" "}
                A_D = <b>{resComp.tolerancias.A_D_mm !== null ? `±${resComp.tolerancias.A_D_mm} mm` : "n/d"}</b> •{" "}
                Retífica R/d = <b>{resComp.retifica.R_sobre_d_N_mm2} N/mm²</b> ({resComp.retifica.status}) •{" "}
                A {resComp.temperatura_C} °C: De={resComp.dilatacao.De_T_mm}, Di={resComp.dilatacao.Di_T_mm} mm
              </div>

              {/* Desenho Técnico SVG */}
              <CompressionDrawingSvg res={resComp} extremidade={extremidade} />

              {/* Gráficos interativos */}
              <CompressionCharts res={resComp} fabricacao={fabricacao} />

              {/* Resumo tabular por temperatura (DIN 2095 / Desenho Técnico) */}
              <section className="break-inside-avoid rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Resumo por Temperatura (DIN 2095 / Desenho Técnico)
                  </h3>
                  <label className="no-print flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
                    Temperaturas [°C]:
                    <input
                      type="text"
                      value={tempsTabelaTexto}
                      onChange={(e) => setTempsTabelaTexto(e.target.value)}
                      className="h-8 w-36 rounded border border-slate-300 bg-white px-2 text-xs dark:border-slate-600 dark:bg-slate-800 dark:text-slate-100"
                    />
                  </label>
                </div>

                <div className="grid gap-4 lg:grid-cols-2">
                  {/* Tabela 1: Forças e tolerâncias */}
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-center text-xs">
                      <thead>
                        <tr className="bg-slate-100 dark:bg-slate-800">
                          <th className="border border-slate-300 px-2 py-1.5 dark:border-slate-700">Força</th>
                          {colunasTemp.map((c, idx) => (
                            <th key={`tf-${c.temp}-${idx}`} className="border border-slate-300 px-2 py-1.5 dark:border-slate-700">
                              Temp. {c.temp} °C
                            </th>
                          ))}
                          <th className="border border-slate-300 px-2 py-1.5 dark:border-slate-700">Tolerância</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(
                          [
                            { label: "F1", key: "P1" as const, tol: resComp.tolerancias.A_F1_N },
                            { label: "F2", key: "P2" as const, tol: resComp.tolerancias.A_F2_N },
                            { label: "Fn", key: "Pn" as const, tol: resComp.tolerancias.A_Fn_N },
                            { label: "Fbl~", key: "Pbl" as const, tol: null },
                          ]
                        ).map((linha) => (
                          <tr key={linha.label}>
                            <td className="border border-slate-300 px-2 py-1 font-semibold dark:border-slate-700">
                              {linha.label}
                            </td>
                            {colunasTemp.map((c, idx) => (
                              <td key={`${linha.label}-${c.temp}-${idx}`} className="border border-slate-300 px-2 py-1 dark:border-slate-700">
                                {Math.round(c.res.pontos[linha.key].F_N)}
                              </td>
                            ))}
                            <td className="border border-slate-300 px-2 py-1 dark:border-slate-700">
                              {linha.tol != null ? `± ${Math.round(linha.tol)} N` : "± - N"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                      Fbl~: valor teórico em bloco.
                    </p>
                  </div>

                  {/* Tabela 2: G, Tensões e Constante C (R) */}
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-center text-xs">
                      <thead>
                        <tr className="bg-slate-100 dark:bg-slate-800">
                          <th className="border border-slate-300 px-2 py-1.5 dark:border-slate-700">Parâmetro</th>
                          {colunasTemp.map((c, idx) => (
                            <th key={`tt-${c.temp}-${idx}`} className="border border-slate-300 px-2 py-1.5 dark:border-slate-700">
                              Temp. {c.temp} °C
                            </th>
                          ))}
                          <th className="border border-slate-300 px-2 py-1.5 dark:border-slate-700">Unid.</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td className="border border-slate-300 px-2 py-1 font-semibold dark:border-slate-700">G</td>
                          {colunasTemp.map((c, idx) => (
                            <td key={`g-${c.temp}-${idx}`} className="border border-slate-300 px-2 py-1 dark:border-slate-700">
                              {Math.round(c.res.constantes.G_MPa)}
                            </td>
                          ))}
                          <td className="border border-slate-300 px-2 py-1 dark:border-slate-700">N/mm²</td>
                        </tr>
                        {[
                          { label: "τi 1", val: (r: typeof resComp) => Math.round(r.pontos.P1.tau_MPa), unit: "N/mm²" },
                          { label: "τi 2", val: (r: typeof resComp) => Math.round(r.pontos.P2.tau_MPa), unit: "N/mm²" },
                          { label: "τi n", val: (r: typeof resComp) => Math.round(r.pontos.Pn.tau_MPa), unit: "N/mm²" },
                          { label: "τi BL", val: (r: typeof resComp) => Math.round(r.pontos.Pbl.tau_MPa), unit: "N/mm²" },
                          {
                            label: "τi kn (Fs)",
                            val: (r: typeof resComp) => Math.round(r.pontos.P2.tau_k_MPa - r.pontos.P1.tau_k_MPa),
                            unit: "N/mm²",
                          },
                          { label: "Constante C", val: (r: typeof resComp) => r.constantes.R_N_mm.toFixed(1), unit: "N/mm" },
                        ].map((linha) => (
                          <tr key={linha.label}>
                            <td className="border border-slate-300 px-2 py-1 font-semibold dark:border-slate-700">
                              {linha.label}
                            </td>
                            {colunasTemp.map((c, idx) => (
                              <td key={`${linha.label}-${c.temp}-${idx}`} className="border border-slate-300 px-2 py-1 dark:border-slate-700">
                                {linha.val(c.res)}
                              </td>
                            ))}
                            <td className="border border-slate-300 px-2 py-1 dark:border-slate-700">{linha.unit}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </section>
            </section>
          </div>
        )}

        {/* ================= ABA: TRAÇÃO ================= */}
        {aba === "tracao" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <aside className="no-print space-y-4 rounded-md border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/70 lg:col-span-4">
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Material</span>
                  <FieldHelp text={HELP_CAMPOS.material} label="Material" />
                </label>
                <select
                  value={matOutro}
                  onChange={(e) => setMatOutro(e.target.value)}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  {matEntries.map((m) => (
                    <option key={m.chave} value={m.chave}>
                      {m.nome}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                  <span className="flex items-center">
                    Temperatura [°C]
                    <FieldHelp text={HELP_CAMPOS.temperatura} label="Temperatura" />
                  </span>
                  <span className="font-mono text-[#00579D] dark:text-sky-400">{tempOutro} °C</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={550}
                  step={5}
                  value={tempOutro}
                  onChange={(e) => setTempOutro(Number(e.target.value))}
                  className="mt-1 w-full accent-sky-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <NumField label="Fio d [mm]" value={trD} step={0.5} onChange={setTrD} help={HELP_CAMPOS.d} />
                <NumField label="Dm [mm]" value={trDm} step={1} onChange={setTrDm} help={HELP_CAMPOS.Dm} />
                <NumField label="Espiras Ativas n" value={trN} step={0.5} onChange={setTrN} help={HELP_CAMPOS.n} />
                <NumField label="L0 [mm]" value={trL0} step={1} onChange={setTrL0} help={HELP_CAMPOS.L0} />
                <NumField label="Pré-tensão F0 [N]" value={trF0} step={5} onChange={setTrF0} help={HELP_CAMPOS.trF0} />
                <NumField label="Curso s [mm]" value={trS} step={1} onChange={setTrS} help={HELP_CAMPOS.trS} />
              </div>
            </aside>

            <section className="space-y-5 lg:col-span-8">
              <AlertaTermicoCard
                verif={verifTermicaOutro}
                sugestoes={sugestoesOutro}
                tempC={tempOutro}
                onTrocarMaterial={setMatOutro}
              />
              <div
                className={`flex items-start gap-3 rounded-md border p-3.5 text-xs ${
                  resTracao.alertas.length === 0
                    ? "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-700/60 dark:bg-emerald-950/40 dark:text-emerald-200"
                    : "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/40 dark:text-amber-200"
                }`}
              >
                {resTracao.alertas.length === 0 ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                ) : (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
                )}
                <div>
                  <div className="font-semibold">
                    {resTracao.alertas.length === 0
                      ? "Nenhum alerta implementado — validar gancho, materiais e critérios aplicáveis"
                      : `${resTracao.alertas.length} alerta(s) encontrado(s)`}
                  </div>
                  {resTracao.alertas.map((a, idx) => (
                    <div key={idx} className="mt-0.5">• {a}</div>
                  ))}
                  {resTracao.avisos.map((a, idx) => <div key={`aviso-${idx}`} className="mt-0.5">• {a}</div>)}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <KpiCard label="Rigidez R" value={`${resTracao.R_N_mm} N/mm`} sub={`G = ${resTracao.G_MPa} MPa | w = ${resTracao.w}`} />
                <KpiCard label="Força Máxima Fmax" value={`${resTracao.F_max_N} N`} sub={`F0 = ${resTracao.F0_N} N | Lmax = ${resTracao.L_max_mm} mm`} />
                <KpiCard label="Tensão τk máx" value={`${resTracao.tau_k_max_MPa} MPa`} sub={`Nominal τ = ${resTracao.tau_max_MPa} MPa`} />
                <KpiCard label="Flexão no Gancho σ" value={`${resTracao.sigma_gancho_MPa} MPa`} sub={`τ0 = ${resTracao.tau_0_MPa} MPa`} />
              </div>

              <TensionDrawingSvg
                d={trD}
                D={trDm}
                n={trN}
                L0={trL0}
                s={trS}
                F0={resTracao.F0_N}
                Fmax={resTracao.F_max_N}
                R={resTracao.R_N_mm}
                w={resTracao.w}
              />

              <TensionChart F0={resTracao.F0_N} R={resTracao.R_N_mm} sTrabalho={trS} Fmax={resTracao.F_max_N} />
            </section>
          </div>
        )}

        {/* ================= ABA: TORÇÃO ================= */}
        {aba === "torcao" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <aside className="no-print space-y-4 rounded-md border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/70 lg:col-span-4">
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Material</span>
                  <FieldHelp text={HELP_CAMPOS.material} label="Material" />
                </label>
                <select
                  value={matOutro}
                  onChange={(e) => setMatOutro(e.target.value)}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  {matEntries.map((m) => (
                    <option key={m.chave} value={m.chave}>
                      {m.nome}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                  <span className="flex items-center">
                    Temperatura [°C]
                    <FieldHelp text={HELP_CAMPOS.temperatura} label="Temperatura" />
                  </span>
                  <span className="font-mono text-[#00579D] dark:text-sky-400">{tempOutro} °C</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={550}
                  step={5}
                  value={tempOutro}
                  onChange={(e) => setTempOutro(Number(e.target.value))}
                  className="mt-1 w-full accent-sky-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <NumField label="Fio d [mm]" value={toD} step={0.5} onChange={setToD} help={HELP_CAMPOS.d} />
                <NumField label="Dm [mm]" value={toDm} step={1} onChange={setToDm} help={HELP_CAMPOS.Dm} />
                <NumField label="Espiras Ativas n" value={toN} step={0.5} onChange={setToN} help={HELP_CAMPOS.n} />
                <NumField label="Ângulo α [°]" value={toAng} step={5} onChange={setToAng} help={HELP_CAMPOS.toAng} />
                <NumField label="Braço [mm]" value={toBraco} step={1} onChange={setToBraco} help={HELP_CAMPOS.toBraco} />
              </div>
            </aside>

            <section className="space-y-5 lg:col-span-8">
              <AlertaTermicoCard
                verif={verifTermicaOutro}
                sugestoes={sugestoesOutro}
                tempC={tempOutro}
                onTrocarMaterial={setMatOutro}
              />
              <div
                className={`flex items-start gap-3 rounded-md border p-3.5 text-xs ${
                  resTorcao.alertas.length === 0
                    ? "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-700/60 dark:bg-emerald-950/40 dark:text-emerald-200"
                    : "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/40 dark:text-amber-200"
                }`}
              >
                {resTorcao.alertas.length === 0 ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                ) : (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
                )}
                <div>
                  <div className="font-semibold">
                    {resTorcao.alertas.length === 0
                      ? "Nenhum alerta implementado — validar materiais e critérios aplicáveis"
                      : `${resTorcao.alertas.length} alerta(s) encontrado(s)`}
                  </div>
                  {resTorcao.alertas.map((a, idx) => (
                    <div key={idx} className="mt-0.5">• {a}</div>
                  ))}
                  {resTorcao.avisos.map((a, idx) => <div key={`aviso-${idx}`} className="mt-0.5">• {a}</div>)}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <KpiCard label="Rigidez Angular R" value={`${resTorcao.R_Nmm_grau} N·mm/°`} sub={`E = ${resTorcao.E_MPa} MPa | w = ${resTorcao.w}`} />
                <KpiCard label="Momento M" value={`${resTorcao.momento_Nmm} N·mm`} sub={`α = ${toAng}°`} />
                <KpiCard label="Força no Braço F" value={`${resTorcao.forca_braco_N} N`} sub={`Braço = ${toBraco} mm`} />
                <KpiCard label="Tensão Flexão σmax" value={`${resTorcao.sigma_max_MPa} MPa`} sub={`Nominal = ${resTorcao.sigma_nom_MPa} MPa (ki = ${resTorcao.k_interno})`} />
              </div>

              <TorsionDrawingSvg
                d={toD}
                D={toDm}
                n={toN}
                anguloGraus={toAng}
                bracoMm={toBraco}
                momentoNmm={resTorcao.momento_Nmm}
                forcaBracoN={resTorcao.forca_braco_N}
                Rgrau={resTorcao.R_Nmm_grau}
                w={resTorcao.w}
              />

              <TorsionChart Rgrau={resTorcao.R_Nmm_grau} anguloGraus={toAng} momentoNmm={resTorcao.momento_Nmm} />
            </section>
          </div>
        )}

        {/* ================= ABA: MOLA PRATO ================= */}
        {aba === "prato" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <aside className="no-print space-y-4 rounded-md border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/70 lg:col-span-4">
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Material</span>
                  <FieldHelp text={HELP_CAMPOS.material} label="Material" />
                </label>
                <select
                  value={matOutro}
                  onChange={(e) => setMatOutro(e.target.value)}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  {matEntries.map((m) => (
                    <option key={m.chave} value={m.chave}>
                      {m.nome}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                  <span className="flex items-center">
                    Temperatura [°C]
                    <FieldHelp text={HELP_CAMPOS.temperatura} label="Temperatura" />
                  </span>
                  <span className="font-mono text-[#00579D] dark:text-sky-400">{tempOutro} °C</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={550}
                  step={5}
                  value={tempOutro}
                  onChange={(e) => setTempOutro(Number(e.target.value))}
                  className="mt-1 w-full accent-sky-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <NumField label="De [mm]" value={prDe} step={1} onChange={setPrDe} help={HELP_CAMPOS.prDe} />
                <NumField label="Di [mm]" value={prDi} step={0.5} onChange={setPrDi} help={HELP_CAMPOS.prDi} />
                <NumField label="Espessura t [mm]" value={prT} step={0.2} onChange={setPrT} help={HELP_CAMPOS.prT} />
                <NumField label="Altura h0 [mm]" value={prH0} step={0.1} onChange={setPrH0} help={HELP_CAMPOS.prH0} />
                <NumField label="Deflexão s [mm]" value={prS} step={0.1} onChange={setPrS} help={HELP_CAMPOS.prS} />
              </div>
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Tipo de empilhamento</span>
                  <FieldHelp text={HELP_CAMPOS.prTipoEmp} label="Tipo de empilhamento" />
                </label>
                <select
                  value={prTipoEmp}
                  onChange={(e) => handlePrTipoEmpChange(e.target.value as "unico" | "serie" | "paralelo" | "misto")}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  <option value="unico">Prato único (1S × 1P)</option>
                  <option value="serie">Em Série (mais curso)</option>
                  <option value="paralelo">Em Paralelo (mais força)</option>
                  <option value="misto">Misto (Série × Paralelo)</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                    <span>Série (S)</span>
                    <FieldHelp text={HELP_CAMPOS.prSerie} label="Série (S)" />
                  </label>
                  <input
                    type="number"
                    min={prTipoEmp === "unico" || prTipoEmp === "paralelo" ? 1 : 2}
                    max={20}
                    step={1}
                    disabled={prTipoEmp === "unico" || prTipoEmp === "paralelo"}
                    value={prSerie}
                    onChange={(e) => setPrSerie(Math.max(1, Number(e.target.value) || 1))}
                    className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  />
                </div>
                <div>
                  <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                    <span>Paralelo (P)</span>
                    <FieldHelp text={HELP_CAMPOS.prPar} label="Paralelo (P)" />
                  </label>
                  <input
                    type="number"
                    min={prTipoEmp === "unico" || prTipoEmp === "serie" ? 1 : 2}
                    max={10}
                    step={1}
                    disabled={prTipoEmp === "unico" || prTipoEmp === "serie"}
                    value={prPar}
                    onChange={(e) => setPrPar(Math.max(1, Number(e.target.value) || 1))}
                    className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  />
                </div>
              </div>
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Série DIN 2093</span>
                  <FieldHelp text={HELP_CAMPOS.prSerieNorma} label="Série DIN 2093" />
                </label>
                <select
                  value={prSerieNorma}
                  onChange={(e) => setPrSerieNorma(e.target.value as SerieMolaPrato)}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  <option value="A">Série A</option>
                  <option value="B">Série B</option>
                  <option value="C">Série C</option>
                </select>
              </div>
            </aside>

            <section className="space-y-5 lg:col-span-8">
              <AlertaTermicoCard
                verif={verifTermicaOutro}
                sugestoes={sugestoesOutro}
                tempC={tempOutro}
                onTrocarMaterial={setMatOutro}
              />
              <div
                className={`flex items-start gap-3 rounded-md border p-3.5 text-xs ${
                  resPrato.alertas.length === 0
                    ? "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-700/60 dark:bg-emerald-950/40 dark:text-emerald-200"
                    : "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/40 dark:text-amber-200"
                }`}
              >
                {resPrato.alertas.length === 0 ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                ) : (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
                )}
                <div>
                  <div className="font-semibold">
                    {resPrato.alertas.length === 0
                      ? `Nenhum alerta implementado — Relação h0/t = ${resPrato.razao_h0_t} (${resPrato.perfil_curva})`
                      : `${resPrato.alertas.length} alerta(s) — Relação h0/t = ${resPrato.razao_h0_t} (${resPrato.perfil_curva})`}
                  </div>
                  {resPrato.alertas.map((a, idx) => (
                    <div key={idx} className="mt-0.5">• {a}</div>
                  ))}
                  {resPrato.avisos.map((a, idx) => <div key={`aviso-${idx}`} className="mt-0.5">• {a}</div>)}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <KpiCard label="Força do Conjunto" value={`${resPrato.F_conjunto_N} N`} sub={`Prato unitário = ${resPrato.F_prato_N} N`} />
                <KpiCard label="Deflexão Conjunto" value={`${resPrato.s_conjunto_mm} mm`} sub={`${prSerie}S × ${prPar}P`} />
                <KpiCard label="Tensão σ superior" value={`${resPrato.sigma_superior_MPa} MPa`} sub={`E = ${resPrato.E_MPa} MPa`} />
                <KpiCard label="Tensão σ inferior" value={`${resPrato.sigma_inferior_MPa} MPa`} sub={`Série ${resPrato.serie}`} />
              </div>

              <DiscSpringDrawingSvg
                De={prDe}
                Di={prDi}
                t={prT}
                h0={prH0}
                s={prS}
                serieEmp={prSerie}
                paraleloEmp={prPar}
                serieNorma={prSerieNorma}
                Fconjunto={resPrato.F_conjunto_N}
              />

              <DiscSpringChart
                h0={prH0}
                sPrato={prS}
                serieEmp={prSerie}
                paraleloEmp={prPar}
                forcaEm={resPrato.forcaEm}
                Fconjunto={resPrato.F_conjunto_N}
                sConjunto={resPrato.s_conjunto_mm}
              />

              {/* Simulador automático de combinações Série × Paralelo */}
              <details className="rounded-md border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
                <summary className="cursor-pointer text-xs font-semibold text-slate-800 dark:text-slate-200">
                  Simular combinações de empilhamento (Série × Paralelo)
                </summary>
                <div className="mt-4 space-y-4">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <NumField label="Curso total desejado [mm]" value={simCursoAlvo} step={0.1} onChange={setSimCursoAlvo} />
                    <NumField label="Máximo em série (S)" value={simMaxSerie} step={1} onChange={setSimMaxSerie} />
                    <NumField label="Máximo em paralelo (P)" value={simMaxPar} step={1} onChange={setSimMaxPar} />
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-700 dark:text-slate-400">
                          <th className="px-2 py-2">Arranjo</th>
                          <th className="px-2 py-2">Total pratos</th>
                          <th className="px-2 py-2">s/prato [mm]</th>
                          <th className="px-2 py-2">Força conj. [N]</th>
                          <th className="px-2 py-2">σ sup [MPa]</th>
                          <th className="px-2 py-2">σ inf [MPa]</th>
                          <th className="px-2 py-2">Status</th>
                          <th className="px-2 py-2">Ação</th>
                        </tr>
                      </thead>
                      <tbody>
                        {simPratoRows.map((row) => (
                          <tr
                            key={row.arranjo}
                            className="border-b border-slate-100 hover:bg-slate-50 dark:border-slate-800/70 dark:hover:bg-slate-800/40"
                          >
                            <td className="px-2 py-1.5 font-semibold text-slate-800 dark:text-slate-200">{row.arranjo}</td>
                            <td className="px-2 py-1.5 text-slate-600 dark:text-slate-300">{row.totalPratos}</td>
                            <td className="px-2 py-1.5 text-slate-600 dark:text-slate-300">{row.sPrato}</td>
                            <td className="px-2 py-1.5 font-medium text-slate-800 dark:text-slate-200">{row.fConj}</td>
                            <td className="px-2 py-1.5 text-slate-600 dark:text-slate-300">{row.sigmaSup}</td>
                            <td className="px-2 py-1.5 text-slate-600 dark:text-slate-300">{row.sigmaInf}</td>
                            <td className="px-2 py-1.5">
                              <span
                                className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                                  row.ok
                                    ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                                    : "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
                                }`}
                              >
                                {row.ok ? "OK" : "Excede limite"}
                              </span>
                            </td>
                            <td className="px-2 py-1.5">
                              <button
                                type="button"
                                onClick={() => {
                                  setPrTipoEmp(
                                    row.nS === 1 && row.nP === 1
                                      ? "unico"
                                      : row.nP === 1
                                        ? "serie"
                                        : row.nS === 1
                                          ? "paralelo"
                                          : "misto"
                                  );
                                  setPrSerie(row.nS);
                                  setPrPar(row.nP);
                                  setPrS(row.sPrato);
                                }}
                                className="rounded border border-[#00579D] px-2 py-0.5 text-[11px] font-medium text-[#00579D] hover:bg-[#00579D] hover:text-white dark:border-sky-500 dark:text-sky-400 dark:hover:bg-sky-600 dark:hover:text-white"
                              >
                                Aplicar
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </details>
            </section>
          </div>
        )}

        {/* ================= ABA: OTIMIZAÇÃO ================= */}
        {aba === "otimizacao" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <aside className="no-print space-y-4 rounded-md border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900/70 lg:col-span-4">
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Tipo de mola para otimizar</span>
                  <FieldHelp text={HELP_CAMPOS.optTipo} label="Tipo de mola para otimizar" />
                </label>
                <select
                  value={optTipo}
                  onChange={(e) => setOptTipo(e.target.value as "compressao" | "tracao" | "torcao" | "prato")}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs font-semibold text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  <option value="compressao">Compressão (EN 13906-1)</option>
                  <option value="tracao">Tração (EN 13906-2)</option>
                  <option value="torcao">Torção (EN 13906-3)</option>
                  <option value="prato">Mola Prato (DIN 2092/2093)</option>
                </select>
              </div>
              <div>
                <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                  <span>Material</span>
                  <FieldHelp text={HELP_CAMPOS.material} label="Material" />
                </label>
                <select
                  value={optMat}
                  onChange={(e) => setOptMat(e.target.value)}
                  className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  {matEntries.map((m) => (
                    <option key={m.chave} value={m.chave}>
                      {m.nome}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                  <span className="flex items-center">
                    Temperatura [°C]
                    <FieldHelp text={HELP_CAMPOS.temperatura} label="Temperatura" />
                  </span>
                  <span className="font-mono text-[#00579D] dark:text-sky-400">{optTemp} °C</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={550}
                  step={5}
                  value={optTemp}
                  onChange={(e) => setOptTemp(Number(e.target.value))}
                  className="mt-1 w-full accent-sky-500"
                />
              </div>

              {optTipo === "compressao" && (
                <div className="space-y-3">
                  <div>
                    <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                      <span>Modo de definição (EN 13906-1 §5)</span>
                      <FieldHelp text={HELP_CAMPOS.optModoComp} label="Modo de definição" />
                    </label>
                    <select
                      value={optModoComp}
                      onChange={(e) => setOptModoComp(e.target.value as "1ponto" | "2pontos")}
                      className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                    >
                      <option value="2pontos">2 pontos (Pré-carga F1, F2 e Curso h)</option>
                      <option value="1ponto">1 ponto (Força F2 e Deflexão s2)</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <NumField label="Fator Segurança (FS)" value={optFs} step={0.05} onChange={setOptFs} help={HELP_CAMPOS.fs} />
                    {optModoComp === "2pontos" ? (
                      <>
                        <NumField label="Pré-carga F1 [N]" value={optF1} step={25} onChange={setOptF1} help={HELP_CAMPOS.optF1} />
                        <NumField label="Força final F2 [N]" value={optF2} step={50} onChange={setOptF2} help={HELP_CAMPOS.optF2} />
                        <NumField label="Curso de operação h [mm]" value={optH} step={1} onChange={setOptH} help={HELP_CAMPOS.optH} />
                      </>
                    ) : (
                      <>
                        <NumField label="Força alvo F2 [N]" value={optF2} step={50} onChange={setOptF2} help={HELP_CAMPOS.optF2} />
                        <div className="col-span-2">
                          <NumField label="Deflexão s2 [mm]" value={optS2} step={2} onChange={setOptS2} help={HELP_CAMPOS.optS2} />
                        </div>
                      </>
                    )}
                  </div>
                </div>
              )}

              {optTipo === "tracao" && (
                <div className="grid grid-cols-2 gap-3">
                  <NumField label="Fator Segurança (FS)" value={optFs} step={0.05} onChange={setOptFs} help={HELP_CAMPOS.fs} />
                  <NumField label="Força máx. Fmax [N]" value={optTrFmax} step={10} onChange={setOptTrFmax} help={HELP_CAMPOS.optTrFmax} />
                  <NumField label="Curso s [mm]" value={optTrS} step={1} onChange={setOptTrS} help={HELP_CAMPOS.trS} />
                  <NumField label="Pré-tensão F0 [N]" value={optTrF0} step={5} onChange={setOptTrF0} help={HELP_CAMPOS.trF0} />
                </div>
              )}

              {optTipo === "torcao" && (
                <div className="grid grid-cols-2 gap-3">
                  <NumField label="Fator Segurança (FS)" value={optFs} step={0.05} onChange={setOptFs} help={HELP_CAMPOS.fs} />
                  <NumField label="Momento M [N·mm]" value={optToM} step={50} onChange={setOptToM} help={HELP_CAMPOS.optToM} />
                  <NumField label="Ângulo α [°]" value={optToAng} step={5} onChange={setOptToAng} help={HELP_CAMPOS.toAng} />
                  <NumField label="Braço [mm]" value={optToBraco} step={1} onChange={setOptToBraco} help={HELP_CAMPOS.toBraco} />
                </div>
              )}

              {optTipo === "prato" && (
                <div className="grid grid-cols-2 gap-3">
                  <NumField label="Força alvo [N]" value={optPrF} step={250} onChange={setOptPrF} help={HELP_CAMPOS.optPrF} />
                  <NumField label="Curso total [mm]" value={optPrS} step={0.2} onChange={setOptPrS} help={HELP_CAMPOS.optPrS} />
                  <div className="col-span-2">
                    <NumField label="De máx [mm] (0=livre)" value={optPrDeMax} step={5} onChange={setOptPrDeMax} help={HELP_CAMPOS.optPrDeMax} />
                  </div>
                </div>
              )}

              {optTipo !== "prato" && (
                <>
                  <div>
                    <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
                      <span>Objetivo</span>
                      <FieldHelp text={HELP_CAMPOS.optObj} label="Objetivo" />
                    </label>
                    <select
                      value={optObj}
                      onChange={(e) => setOptObj(e.target.value as "massa" | "tensao")}
                      className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                    >
                      <option value="massa">Minimizar Massa</option>
                      <option value="tensao">Minimizar Tensão</option>
                    </select>
                  </div>
                  <label className="flex items-center gap-2 text-xs text-slate-700 dark:text-slate-300">
                    <input type="checkbox" checked={optBitola} onChange={(e) => setOptBitola(e.target.checked)} />
                    Bitola comercial (EN 10270)
                  </label>
                </>
              )}

              <button
                onClick={executarOtimizacao}
                disabled={verifTermicaOpt.bloqueado}
                className="h-9 w-full rounded-md bg-[#00579D] px-4 text-xs font-semibold text-white hover:bg-[#00457c] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {verifTermicaOpt.bloqueado ? "Otimização bloqueada (T > limite)" : "Executar Otimização"}
              </button>
            </aside>

            <section className="space-y-5 lg:col-span-8">
              <AlertaTermicoCard
                verif={verifTermicaOpt}
                sugestoes={sugestoesOpt}
                tempC={optTemp}
                onTrocarMaterial={setOptMat}
              />
              {optTipo === "compressao" &&
                (!optRes ? (
                  <div className="rounded-md border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-xs text-slate-500 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-400">
                    Configure os parâmetros ao lado e clique em <b>Executar Otimização</b> para encontrar a mola de compressão ideal.
                  </div>
                ) : (
                  <>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                      <KpiCard label="Fio d comercial" value={`${optRes.resultado.geometria.d_mm} mm`} />
                      <KpiCard label="Diâmetro Dm" value={`${optRes.resultado.geometria.D_mm} mm`} />
                      <KpiCard label="Espiras Ativas n" value={`${optRes.resultado.geometria.n}`} />
                      <KpiCard label="L0" value={`${optRes.resultado.geometria.L0_mm} mm`} />
                      <KpiCard label="Massa" value={`${optRes.resultado.massa_kg.toFixed(3)} kg`} />
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300">
                      <span>
                        R = <b>{optRes.resultado.constantes.R_N_mm} N/mm</b> •{" "}
                        L1 = <b>{optRes.resultado.pontos.P1.L_mm} mm</b> (s1 = {optRes.resultado.pontos.P1.s_mm}) •{" "}
                        L2 = <b>{optRes.resultado.pontos.P2.L_mm} mm</b> (s2 = {optRes.resultado.pontos.P2.s_mm}) •{" "}
                        h = <b>{(optRes.resultado.pontos.P2.s_mm - optRes.resultado.pontos.P1.s_mm).toFixed(2)} mm</b> •{" "}
                        τkh = <b>{(optRes.resultado.pontos.P2.tau_k_MPa - optRes.resultado.pontos.P1.tau_k_MPa).toFixed(1)} MPa</b>
                      </span>
                      <button
                        type="button"
                        onClick={() => {
                          setMatKey(optMat);
                          setTempC(optTemp);
                          setD(optRes.resultado.geometria.d_mm);
                          setDm(optRes.resultado.geometria.D_mm);
                          setN(optRes.resultado.geometria.n);
                          setNtIn(0);
                          setL0(optRes.resultado.geometria.L0_mm);
                          setS1(optRes.resultado.pontos.P1.s_mm);
                          setS2(optRes.resultado.pontos.P2.s_mm);
                          setFsAlvo(optFs);
                          setAba("compressao");
                        }}
                        className="rounded border border-[#00579D] px-2.5 py-1 text-[11px] font-semibold text-[#00579D] hover:bg-[#00579D] hover:text-white dark:border-sky-500 dark:text-sky-400 dark:hover:bg-sky-600 dark:hover:text-white"
                      >
                        Aplicar na aba Compressão
                      </button>
                    </div>
                    <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">Resultado preliminar. {optRes.resultado.avisos.join(" ")}</div>
                    <CompressionDrawingSvg res={optRes.resultado} extremidade="fechada_retificada" />
                  </>
                ))}

              {optTipo === "tracao" &&
                (!optTrRes ? (
                  <div className="rounded-md border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-xs text-slate-500 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-400">
                    Configure os parâmetros de <b>Tração</b> ao lado e clique em <b>Executar Otimização</b>.
                  </div>
                ) : (
                  <>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                      <KpiCard label="Fio d" value={`${optTrRes.d_mm} mm`} />
                      <KpiCard label="Diâmetro Dm" value={`${optTrRes.D_mm} mm`} />
                      <KpiCard label="Espiras Ativas n" value={`${optTrRes.n}`} />
                      <KpiCard label="L0 aprox." value={`${optTrRes.L0_mm} mm`} />
                      <KpiCard label="Massa" value={`${optTrRes.massa_kg.toFixed(3)} kg`} />
                    </div>
                    <TensionDrawingSvg
                      d={optTrRes.d_mm}
                      D={optTrRes.D_mm}
                      n={optTrRes.n}
                      L0={optTrRes.L0_mm}
                      s={optTrS}
                      F0={optTrRes.resultado.F0_N}
                      Fmax={optTrRes.resultado.F_max_N}
                      R={optTrRes.resultado.R_N_mm}
                      w={optTrRes.resultado.w}
                    />
                  </>
                ))}

              {optTipo === "torcao" &&
                (!optToRes ? (
                  <div className="rounded-md border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-xs text-slate-500 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-400">
                    Configure os parâmetros de <b>Torção</b> ao lado e clique em <b>Executar Otimização</b>.
                  </div>
                ) : (
                  <>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                      <KpiCard label="Fio d" value={`${optToRes.d_mm} mm`} />
                      <KpiCard label="Diâmetro Dm" value={`${optToRes.D_mm} mm`} />
                      <KpiCard label="Espiras Ativas n" value={`${optToRes.n}`} />
                      <KpiCard label="Tensão σmax" value={`${optToRes.resultado.sigma_max_MPa} MPa`} />
                      <KpiCard label="Massa" value={`${optToRes.massa_kg.toFixed(3)} kg`} />
                    </div>
                    <TorsionDrawingSvg
                      d={optToRes.d_mm}
                      D={optToRes.D_mm}
                      n={optToRes.n}
                      anguloGraus={optToAng}
                      bracoMm={optToBraco}
                      momentoNmm={optToRes.resultado.momento_Nmm}
                      forcaBracoN={optToRes.resultado.forca_braco_N}
                      Rgrau={optToRes.resultado.R_Nmm_grau}
                      w={optToRes.resultado.w}
                    />
                  </>
                ))}

              {optTipo === "prato" &&
                (!optPrRes ? (
                  <div className="rounded-md border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-xs text-slate-500 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-400">
                    Configure a força e o curso total desejados para <b>Mola Prato (DIN 2093)</b> e clique em <b>Executar Otimização</b>.
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div
                      className={`rounded-md border p-3 text-xs font-medium ${
                        optPrRes.sucesso
                          ? "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-700/60 dark:bg-emerald-950/40 dark:text-emerald-200"
                          : "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/40 dark:text-amber-200"
                      }`}
                    >
                      {optPrRes.mensagem}
                    </div>
                    {optPrRes.melhor && (
                      <DiscSpringDrawingSvg
                        De={optPrRes.melhor.De_mm}
                        Di={optPrRes.melhor.Di_mm}
                        t={optPrRes.melhor.t_mm}
                        h0={optPrRes.melhor.h0_mm}
                        s={optPrRes.melhor.s_prato_mm}
                        serieEmp={optPrRes.melhor.nS}
                        paraleloEmp={optPrRes.melhor.nP}
                        serieNorma={optPrRes.melhor.resultado.serie}
                        Fconjunto={optPrRes.melhor.F_conjunto_N}
                      />
                    )}
                    {optPrRes.ranking.length > 0 && (
                      <div className="overflow-x-auto rounded-md border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900/70">
                        <table className="w-full border-collapse text-left text-xs">
                          <thead>
                            <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-700 dark:text-slate-400">
                              <th className="px-2 py-2">Prato DIN 2093</th>
                              <th className="px-2 py-2">Arranjo</th>
                              <th className="px-2 py-2">Pratos</th>
                              <th className="px-2 py-2">s/prato</th>
                              <th className="px-2 py-2">Força [N]</th>
                              <th className="px-2 py-2">Erro %</th>
                              <th className="px-2 py-2">σ pico [MPa]</th>
                              <th className="px-2 py-2">L0 [mm]</th>
                            </tr>
                          </thead>
                          <tbody>
                            {optPrRes.ranking.map((c, idx) => (
                              <tr key={idx} className="border-b border-slate-100 dark:border-slate-800/70">
                                <td className="px-2 py-1.5 font-medium text-slate-800 dark:text-slate-200">
                                  {c.De_mm}×{c.Di_mm}×{c.t_mm}
                                </td>
                                <td className="px-2 py-1.5 font-semibold text-[#00579D] dark:text-sky-400">{c.arranjo}</td>
                                <td className="px-2 py-1.5">{c.total_pratos}</td>
                                <td className="px-2 py-1.5">{c.s_prato_mm} mm</td>
                                <td className="px-2 py-1.5 font-medium">{c.F_conjunto_N}</td>
                                <td className="px-2 py-1.5">{c.erro_forca_pct}%</td>
                                <td className="px-2 py-1.5">{c.sigma_pico_MPa}</td>
                                <td className="px-2 py-1.5">{c.L0_pilha_mm}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                ))}
            </section>
          </div>
        )}
          </div>
        </main>
      </div>
    </div>
  );
}

function FieldHelp({ text, label }: { text: string; label?: string }) {
  const [open, setOpen] = useState(false);

  return (
    <span
      className="relative ml-1.5 inline-flex items-center align-middle"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onKeyDown={(e) => {
        if (e.key === "Escape") setOpen(false);
      }}
    >
      <button
        type="button"
        aria-label={label ? `Ajuda sobre ${label}` : "Ajuda do campo"}
        aria-expanded={open}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onClick={(e) => {
          e.preventDefault();
          setOpen((v) => !v);
        }}
        className="inline-flex h-4 w-4 items-center justify-center rounded-full border border-slate-400/70 text-[10px] font-bold leading-none text-slate-500 transition hover:border-[#00579D] hover:bg-[#00579D] hover:text-white focus:outline-none focus:ring-2 focus:ring-sky-500 dark:border-slate-500 dark:text-slate-400 dark:hover:border-sky-400 dark:hover:bg-sky-500 dark:hover:text-slate-950"
      >
        ?
      </button>

      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-0 z-50 mb-2 w-60 rounded-md border border-slate-200 bg-white p-2.5 text-left text-[11px] font-normal leading-snug text-slate-700 shadow-lg dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
        >
          {text}
        </span>
      )}
    </span>
  );
}

function NumField({
  label,
  value,
  step,
  onChange,
  help,
}: {
  label: string;
  value: number;
  step: number;
  onChange: (v: number) => void;
  help?: string;
}) {
  const [text, setText] = useState(String(value));
  const [focused, setFocused] = useState(false);

  const displayValue = focused ? text : String(value);

  return (
    <div>
      <label className="flex items-center text-xs text-slate-500 dark:text-slate-400">
        <span>{label}</span>
        {help && <FieldHelp text={help} label={label} />}
      </label>
      <input
        type="number"
        step={step}
        value={displayValue}
        onFocus={(e) => {
          setFocused(true);
          if (value === 0) {
            setText("");
          } else {
            setText(String(value));
            e.currentTarget.select();
          }
        }}
        onChange={(e) => {
          let raw = e.target.value;
          if (/^0\d/.test(raw)) {
            raw = raw.replace(/^0+/, "");
          }
          setText(raw);
          if (raw === "" || raw === "-" || raw === ".") {
            onChange(0);
            return;
          }
          const num = Number(raw);
          if (!Number.isNaN(num)) {
            onChange(num);
          }
        }}
        onBlur={() => {
          setFocused(false);
          setText(String(value));
        }}
        className="mt-1 h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
      />
    </div>
  );
}

function KpiCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-md border border-slate-200 bg-slate-50 p-3.5 dark:border-slate-800 dark:bg-slate-900/80">
      <div className="text-[11px] text-slate-500 dark:text-slate-400">{label}</div>
      <div className="mt-1 text-lg font-bold text-slate-900 dark:text-white">{value}</div>
      {sub && <div className="mt-0.5 text-[11px] text-[#00579D] dark:text-sky-400">{sub}</div>}
    </div>
  );
}

function AlertaTermicoCard({
  verif,
  sugestoes,
  tempC,
  onTrocarMaterial,
}: {
  verif: ReturnType<typeof verificarLimiteTermico>;
  sugestoes: ReturnType<typeof sugerirMateriaisParaTemperatura>;
  tempC: number;
  onTrocarMaterial: (chave: string) => void;
}) {
  if (verif.status === "OK") return null;

  const isBloq = verif.bloqueado;
  return (
    <div
      className={`rounded-md border p-3 text-xs ${
        isBloq
          ? "border-red-500/70 bg-red-50 text-red-950 dark:border-red-500/50 dark:bg-red-950/30 dark:text-red-200"
          : "border-amber-500/60 bg-amber-50 text-amber-950 dark:border-amber-500/50 dark:bg-amber-950/30 dark:text-amber-200"
      }`}
    >
      <p className="font-semibold uppercase tracking-wide">
        {isBloq ? "Bloqueio Térmico — Fora do Limite do Material" : "Alerta de Baixa Temperatura"}
      </p>
      {verif.mensagem && <p className="mt-1">{verif.mensagem}</p>}
      {isBloq && (
        <div className="mt-2 border-t border-red-300/60 pt-2 dark:border-red-700/60">
          {sugestoes.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {sugestoes.map((sug) => (
                <button
                  key={sug.codigo}
                  type="button"
                  onClick={() => onTrocarMaterial(sug.codigo)}
                  className="rounded-lg border border-red-400 bg-white px-2.5 py-1 text-[11px] font-medium text-red-900 transition hover:bg-red-100 dark:border-red-600 dark:bg-slate-900 dark:text-red-200 dark:hover:bg-red-900/40"
                >
                  Usar {sug.nome} (até {sug.tempMaxC} °C)
                </button>
              ))}
            </div>
          ) : (
            <p className="text-[11px]">
              Nenhum material cadastrado suporta {tempC} °C. Reduza a temperatura ou cadastre uma liga compatível.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
