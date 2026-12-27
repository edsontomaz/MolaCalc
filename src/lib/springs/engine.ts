import { MaterialMola, obterMaterial, temperaturaForaCurva, shearModulus, youngModulus } from "./materials";

export type TipoFabricacao = "enrolada_a_frio" | "enrolada_a_quente";
export type TipoExtremidade = "fechada_retificada" | "fechada_nao_retificada";
export type RegimeCarga = "estatico" | "dinamico";
export type GrauDIN2095 = 1 | 2 | 3;
export type ClasseToleranciaFio = "auto" | "T3" | "T4" | "T5" | "DIN_2076_C";
export type SerieMolaPrato = "A" | "B" | "C";
export type OrigemTolFio = "EN_10218_2_AUTO" | "EN_10218_2_T3" | "EN_10218_2_T4" | "EN_10218_2_T5" | "DIN_2076_C" | "MANUAL";

export interface ToleranciaFioResult {
  classe: string;
  origem: OrigemTolFio;
  tolMm: number;
  dMinMm: number;
  dMaxMm: number;
  validada: boolean;
}

const TABELA_DIN_2076_C: Array<{ dMaxFaixa: number; tolMm: number }> = [
  { dMaxFaixa: 1.0, tolMm: 0.01 },
  { dMaxFaixa: 2.0, tolMm: 0.015 },
  { dMaxFaixa: 3.0, tolMm: 0.02 },
  { dMaxFaixa: 4.5, tolMm: 0.025 },
  { dMaxFaixa: 6.0, tolMm: 0.03 },
  { dMaxFaixa: 10.0, tolMm: 0.04 },
  { dMaxFaixa: 16.0, tolMm: 0.05 },
];

export function resolverToleranciaFio(
  dMm: number,
  modo: "AUTO" | "T3" | "T4" | "T5" | "DIN_2076_C" = "AUTO",
  dMaxOverride?: number
): ToleranciaFioResult {
  if (dMaxOverride && dMaxOverride > 0) {
    return {
      classe: "Manual / Certificado",
      origem: "MANUAL",
      tolMm: Number((dMaxOverride - dMm).toFixed(4)),
      dMinMm: Number((2 * dMm - dMaxOverride).toFixed(4)),
      dMaxMm: Number(dMaxOverride.toFixed(4)),
      validada: true,
    };
  }

  if (modo === "DIN_2076_C") {
    const faixa = TABELA_DIN_2076_C.find((f) => dMm <= f.dMaxFaixa);
    const tol = faixa ? faixa.tolMm : 0.04 * dMm;
    return {
      classe: "DIN 2076 C",
      origem: "DIN_2076_C",
      tolMm: tol,
      dMinMm: Number((dMm - tol).toFixed(4)),
      dMaxMm: Number((dMm + tol).toFixed(4)),
      validada: Boolean(faixa),
    };
  }

  const classe = modo === "AUTO" ? (dMm <= 0.8 ? "T5" : dMm <= 10 ? "T4" : "T3") : modo;
  const fator = classe === "T5" ? 0.01 : classe === "T4" ? 0.015 : 0.021;
  const tol = Number((fator * dMm).toFixed(4));

  return {
    classe: `EN 10218-2 (${classe})`,
    origem: `EN_10218_2_${classe}` as OrigemTolFio,
    tolMm: tol,
    dMinMm: Number((dMm - tol).toFixed(4)),
    dMaxMm: Number((dMm + tol).toFixed(4)),
    validada: false,
  };
}

export type StatusTermico = "OK" | "ALERTA_BAIXA_TEMP" | "BLOQUEADO_ALTA_TEMP";

export interface VerificacaoTermica {
  status: StatusTermico;
  bloqueado: boolean;
  tempC: number;
  tempMinC: number;
  tempMaxC: number;
  mensagem: string | null;
}

export function verificarLimiteTermico(
  tempC: number,
  material: MaterialMola
): VerificacaoTermica {
  const tempMaxC = material.tempMaxRecomendadaC ?? 80;
  const tempMinC = material.tempMinRecomendadaC ?? -30;

  if (tempC > tempMaxC) {
    return {
      status: "BLOQUEADO_ALTA_TEMP",
      bloqueado: true,
      tempC,
      tempMinC,
      tempMaxC,
      mensagem: `Temperatura (${tempC} °C) excede o limite de referência de ${material.nome} (${tempMaxC} °C). Limites de tensão (τ_adm / FS) não são válidos nessa condição.`,
    };
  }

  if (tempC < tempMinC) {
    return {
      status: "ALERTA_BAIXA_TEMP",
      bloqueado: false,
      tempC,
      tempMinC,
      tempMaxC,
      mensagem: `Temperatura abaixo de ${tempMinC} °C: considerar redução da resistência ao impacto ao entalhe (EN 13906-1 §6.4).`,
    };
  }

  return { status: "OK", bloqueado: false, tempC, tempMinC, tempMaxC, mensagem: null };
}

export interface VerificacaoTensoes {
  estaticoOk: boolean | null;
  dinamicoOk: boolean | null;
  blocoOk: boolean | null;
  tauC: number;
  tauCZul: number | null;
  tauKh: number;
  statusResumo: "APROVADO" | "REPROVADO" | "PENDENTE_DADOS";
}

export function verificarTensoesSeparadas(params: {
  regime: "ESTATICO" | "QUASE_ESTATICO" | "DINAMICO";
  fabricacao: "FRIO" | "QUENTE";
  tau2: number;
  tauK1: number;
  tauK2: number;
  tauC: number;
  tauAdmRef: number | null;
  tauCZul: number | null;
  limiteFadigaOk: boolean | null;
  fsAlvo: number;
}): VerificacaoTensoes {
  const { regime, tau2, tauK1, tauK2, tauC, tauAdmRef, tauCZul, limiteFadigaOk, fsAlvo } = params;
  const tauKh = Number((tauK2 - tauK1).toFixed(2));
  const fs = Math.max(fsAlvo, 1);

  const estaticoOk =
    regime !== "DINAMICO" && tauAdmRef != null ? tau2 <= tauAdmRef / fs : null;

  const dinamicoOk = regime === "DINAMICO" ? limiteFadigaOk : null;
  const blocoOk = tauCZul != null ? tauC <= tauCZul : null;

  const reprovado = estaticoOk === false || dinamicoOk === false || blocoOk === false;
  const pendente =
    blocoOk === null ||
    (regime === "DINAMICO" && dinamicoOk === null) ||
    (regime !== "DINAMICO" && estaticoOk === null);

  return {
    estaticoOk,
    dinamicoOk,
    blocoOk,
    tauC: Number(tauC.toFixed(2)),
    tauCZul: tauCZul != null ? Number(tauCZul.toFixed(2)) : null,
    tauKh,
    statusResumo: reprovado ? "REPROVADO" : pendente ? "PENDENTE_DADOS" : "APROVADO",
  };
}

export const FATOR_Q_DIN2095: Record<GrauDIN2095, number> = {
  1: 0.63,
  2: 1.0,
  3: 1.6,
};

const round = (v: number, dec = 2) => {
  const f = 10 ** dec;
  return Math.round(v * f) / f;
};

export function toleranciaFioEN10218_2(dMm: number, classe: ClasseToleranciaFio = "auto") {
  if (classe === "DIN_2076_C") {
    const r = resolverToleranciaFio(dMm, "DIN_2076_C");
    return {
      classe: r.classe,
      tol_mm: r.tolMm,
      d_min_mm: r.dMinMm,
      d_max_mm: r.dMaxMm,
      ovalizacao_max_mm: r.tolMm,
    };
  }
  let classeEff: "T3" | "T4" | "T5";
  if (classe === "auto") {
    classeEff = dMm <= 0.8 ? "T5" : dMm <= 10.0 ? "T4" : "T3";
  } else {
    classeEff = classe;
  }
  const fatores = { T3: 0.021, T4: 0.015, T5: 0.01 };
  const tol = fatores[classeEff] * dMm;
  return {
    classe: classeEff,
    tol_mm: round(tol, 4),
    d_min_mm: round(dMm - tol, 4),
    d_max_mm: round(dMm + tol, 4),
    ovalizacao_max_mm: round(tol, 4),
  };
}

const TABELA_AD_EN15800: Array<[number, number, Record<GrauDIN2095, [number, number, number]>]> = [
  [0.63, 1.0, { 1: [0.05, 0.07, 0.1], 2: [0.07, 0.1, 0.15], 3: [0.1, 0.15, 0.2] }],
  [1.0, 1.6, { 1: [0.05, 0.07, 0.1], 2: [0.08, 0.1, 0.15], 3: [0.15, 0.2, 0.3] }],
  [1.6, 2.5, { 1: [0.07, 0.1, 0.15], 2: [0.1, 0.15, 0.2], 3: [0.2, 0.3, 0.4] }],
  [2.5, 4.0, { 1: [0.1, 0.1, 0.15], 2: [0.15, 0.2, 0.25], 3: [0.3, 0.4, 0.5] }],
  [4.0, 6.3, { 1: [0.1, 0.15, 0.2], 2: [0.2, 0.25, 0.3], 3: [0.4, 0.5, 0.6] }],
  [6.3, 10.0, { 1: [0.15, 0.15, 0.2], 2: [0.25, 0.3, 0.35], 3: [0.5, 0.6, 0.7] }],
  [10.0, 16.0, { 1: [0.15, 0.2, 0.25], 2: [0.3, 0.35, 0.4], 3: [0.6, 0.7, 0.8] }],
  [16.0, 25.0, { 1: [0.2, 0.25, 0.3], 2: [0.35, 0.45, 0.5], 3: [0.7, 0.9, 1.0] }],
  [25.0, 31.5, { 1: [0.25, 0.3, 0.35], 2: [0.4, 0.5, 0.6], 3: [0.8, 1.0, 1.2] }],
  [31.5, 40.0, { 1: [0.25, 0.3, 0.35], 2: [0.5, 0.6, 0.7], 3: [1.0, 1.2, 1.5] }],
  [40.0, 50.0, { 1: [0.3, 0.4, 0.5], 2: [0.6, 0.8, 0.9], 3: [1.2, 1.5, 1.8] }],
  [50.0, 63.0, { 1: [0.4, 0.5, 0.6], 2: [0.8, 1.0, 1.1], 3: [1.5, 2.0, 2.3] }],
  [63.0, 80.0, { 1: [0.5, 0.7, 0.8], 2: [1.0, 1.2, 1.4], 3: [1.8, 2.4, 2.8] }],
  [80.0, 100.0, { 1: [0.6, 0.8, 0.9], 2: [1.2, 1.5, 1.7], 3: [2.3, 3.0, 3.5] }],
  [100.0, 125.0, { 1: [0.7, 1.0, 1.1], 2: [1.4, 1.9, 2.2], 3: [2.8, 3.7, 4.4] }],
  [125.0, 160.0, { 1: [0.9, 1.2, 1.4], 2: [1.8, 2.3, 2.7], 3: [3.5, 4.6, 5.4] }],
  [160.0, 200.0, { 1: [1.2, 1.5, 1.7], 2: [2.1, 2.9, 3.3], 3: [4.2, 5.7, 6.6] }],
];

export function toleranciaDiametroAD(dMedio: number, w: number, grau: GrauDIN2095): number | null {
  if (dMedio <= 0.63 || dMedio > 200.0) return null;
  const idx = w <= 8.0 ? 0 : w <= 14.0 ? 1 : 2;
  for (const [dMin, dMax, vals] of TABELA_AD_EN15800) {
    if (dMin < dMedio && dMedio <= dMax) return vals[grau][idx];
  }
  return null;
}

export function tauCZulQuenteEN10089(dMm: number): number {
  const pts: Array<[number, number]> = [
    [8, 960],
    [10, 930],
    [15, 875],
    [20, 835],
    [30, 790],
    [40, 755],
    [50, 730],
    [60, 710],
  ];
  if (dMm <= pts[0][0]) return pts[0][1];
  if (dMm >= pts[pts.length - 1][0]) return pts[pts.length - 1][1];
  for (let i = 0; i < pts.length - 1; i++) {
    const [x0, y0] = pts[i];
    const [x1, y1] = pts[i + 1];
    if (x0 <= dMm && dMm <= x1) return y0 + ((y1 - y0) * (dMm - x0)) / (x1 - x0);
  }
  return pts[pts.length - 1][1];
}

export interface MolaCompressaoInput {
  nomeProjeto: string;
  materialChave: string;
  d: number;
  D: number;
  n: number;
  L0: number;
  tempC: number;
  s1: number;
  s2: number;
  nt?: number | null;
  dMax?: number | null;
  dMaxOverride?: number | null;
  saOverride?: number | null;
  tauAdm?: number | null;
  fabricacao: TipoFabricacao;
  extremidade: TipoExtremidade;
  regime: RegimeCarga;
  grauDIN2095: GrauDIN2095;
  assentamentoNu: number; // 0.5, 0.7, 1.0, 2.0
  fatorSeguranca: number;
  classeTolFio: ClasseToleranciaFio;
  rmMpa?: number | null;
  dhAlojamentoMm?: number | null;
  ddGuiaMm?: number | null;
  forcaTransversalN: number;
  velocidadeImpactoMs: number;
  shotPeened: boolean;
  ambienteCorrosivo: boolean;
  espectroCiclos?: Array<[number, number, number]>;
}

export interface PontoOperacao {
  s_mm: number;
  L_mm: number;
  F_N: number;
  tau_MPa: number;
  tau_k_MPa: number;
  W_Nmm: number;
}

export interface MolaCompressaoResult {
  projeto: string;
  material: MaterialMola;
  temperatura_C: number;
  massa_kg: number;
  geometria: {
    d_mm: number;
    D_mm: number;
    De_mm: number;
    Di_mm: number;
    n: number;
    nt: number;
    w: number;
    L0_mm: number;
    Lc_mm: number;
    Sa_mm: number;
    Ln_mm: number;
    sc_mm: number;
    sn_mm: number;
    delta_De_mm: number;
  };
  constantes: {
    G_MPa: number;
    E_MPa: number;
    R_N_mm: number;
    k_bergstrasser: number;
    k_wahl: number;
  };
  pontos: { P1: PontoOperacao; P2: PontoOperacao; Pn: PontoOperacao; Pbl: PontoOperacao };
  flambagem: {
    nu: number;
    lambda_nu: number;
    s2_sobre_L0: number;
    sK_mm: number | null;
    estavel: boolean;
  };
  tolerancias: {
    Q: number;
    k_f: number;
    a_F: number;
    A_D_mm: number | null;
    A_L0_mm: number;
    A_F1_N: number;
    A_F2_N: number;
    A_Fn_N: number;
    e1_max_mm: number;
    e2_max_mm: number;
  };
  toleranciaFio: {
    classe: string;
    tol_mm: number;
    d_min_mm: number;
    d_max_mm: number;
    ovalizacao_max_mm: number;
    origem_d_max: string;
  };
  retifica: { R_sobre_d_N_mm2: number; status: string };
  dilatacao: { alpha_1_C: number; delta_T_C: number; L0_T_mm: number; De_T_mm: number; Di_T_mm: number };
  frequenciaNaturalHz: number;
  relaxacao48h: { relaxacao_48h_pct: number | null; tau_MPa: number; temperatura_C: number; fonte: string; foraFaixa: boolean };
  goodman: {
    tau_kU_MPa: number;
    tau_kO_MPa: number;
    tau_kh_MPa: number;
    limite_tau_kO_MPa: number;
    tau_kO_0_MPa: number;
    tau_kO_max_MPa: number;
    tau_kU_joelho_MPa: number;
    aprovado_vida_infinita: boolean;
  };
  cargaTransversal: {
    FQ_N: number;
    eta: number;
    RQ_N_mm: number;
    sQ_mm: number;
    tau_max_MPa: number;
    tau_k_max_MPa: number;
    FQ_lim_apoio_N: number;
    apoio_ok: boolean;
  } | null;
  tensaoImpactoMPa: number;
  shotPeening: { viavel: boolean; a0_mm: number };
  nLimiteVidaInfinita: number;
  tauAdmMPa: number;
  tauAdmEfetivoMPa: number;
  tauCZulMPa: number | null;
  origemTauCZul: string;
  fsAlvo: number;
  fsReal: number | null;
  verificacaoTermica: VerificacaoTermica;
  verificacaoTensoes: VerificacaoTensoes;
  alertas: string[];
  avisos: string[];
  palmgrenMiner: { dano_total_D: number; aprovado: boolean; blocos: Array<{ tau_kU: number; tau_kO: number; n_ciclos: number; N_estimado: number | null; dano_parcial: number }> } | null;
}

export function estimarRelaxacao48h(
  mat: MaterialMola,
  fabricacao: TipoFabricacao,
  d: number,
  tauMpa: number,
  tempC: number
) {
  const interp = (pts: Array<[number, number]>, x: number) => {
    if (x <= pts[0][0]) return Math.max(0, pts[0][1] * (x / pts[0][0]));
    if (x >= pts[pts.length - 1][0]) {
      const [x0, y0] = pts[pts.length - 2];
      const [x1, y1] = pts[pts.length - 1];
      return Math.max(0, y1 + ((y1 - y0) / (x1 - x0)) * (x - x1));
    }
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i];
      const [x1, y1] = pts[i + 1];
      if (x0 <= x && x <= x1) return y0 + ((y1 - y0) * (x - x0)) / (x1 - x0);
    }
    return 0;
  };

  const interpT = (tab: Record<number, Array<[number, number]>>, tVal: number) => {
    const ts = Object.keys(tab)
      .map(Number)
      .sort((a, b) => a - b);
    const tc = Math.max(ts[0], Math.min(ts[ts.length - 1], tVal));
    for (let i = 0; i < ts.length - 1; i++) {
      const t0 = ts[i];
      const t1 = ts[i + 1];
      if (t0 <= tc && tc <= t1) {
        const f = (tc - t0) / (t1 - t0);
        return (1 - f) * interp(tab[t0], tauMpa) + f * interp(tab[t1], tauMpa);
      }
    }
    return interp(tab[ts[ts.length - 1]], tauMpa);
  };

  let pct = 0;
  let fonte = "";
  let foraFaixa = false;

  if (fabricacao === "enrolada_a_quente" || mat.norma.includes("EN 10089")) {
    pct = interpT(
      {
        20: [
          [450, 1.0],
          [600, 2.5],
          [700, 4.4],
          [800, 7.5],
        ],
        80: [
          [450, 3.2],
          [600, 5.8],
          [700, 8.6],
          [800, 12.4],
        ],
      },
      tempC
    );
    fonte = "EN 13906-1 Fig. 9 (EN 10089 a quente)";
    foraFaixa = tempC < 20 || tempC > 80 || !mat.norma.includes("EN 10089") || tauMpa < 450 || tauMpa > 800;
  } else if (mat.nome.toUpperCase().includes("CRV") || mat.nome.toUpperCase().includes("51CRV4")) {
    pct = interpT({
      20: [[300, 0.3], [500, 1.0], [700, 2.2], [850, 3.5]],
      80: [[300, 0.5], [500, 1.8], [700, 4.5], [850, 7.3]],
      120: [[300, 0.7], [500, 2.2], [700, 5.6], [850, 9.2]],
      160: [[300, 1.0], [500, 2.9], [700, 7.0], [800, 11.0]],
      200: [[300, 1.5], [500, 4.3], [650, 8.5], [720, 11.5]],
    }, tempC);
    fonte = "EN 13906-1 Fig. A.4 (CrV, ref. d=3 mm)";
    foraFaixa = tempC < 20 || tempC > 200 || tauMpa < 300 || tauMpa > 720;
  } else {
    const c1: Record<number, Array<[number, number]>> = {
      20: [
        [400, 0.5],
        [600, 1.4],
        [750, 2.6],
        [850, 4.0],
      ],
      40: [
        [400, 1.1],
        [600, 2.7],
        [750, 5.2],
        [850, 8.0],
      ],
      80: [
        [400, 1.8],
        [600, 4.3],
        [750, 8.0],
        [850, 12.0],
      ],
    };
    const c6: Record<number, Array<[number, number]>> = {
      20: [
        [350, 0.5],
        [500, 1.2],
        [650, 2.5],
        [750, 4.0],
      ],
      40: [
        [350, 1.6],
        [500, 3.0],
        [650, 5.3],
        [750, 8.0],
      ],
      80: [
        [350, 2.9],
        [500, 5.2],
        [650, 8.6],
        [750, 12.0],
      ],
    };
    const fd = (Math.max(1, Math.min(6, d)) - 1) / 5;
    pct = (1 - fd) * interpT(c1, tempC) + fd * interpT(c6, tempC);
    fonte = "EN 13906-1 Fig. A.2 (ref. EN 10270-2 VDC/FDC)";
    foraFaixa = tempC < 20 || tempC > 80 || d < 1 || d > 6 || !mat.norma.includes("EN 10270-2") || tauMpa < 400 || tauMpa > 750;
  }

  return {
    relaxacao_48h_pct: foraFaixa ? null : round(pct, 2),
    tau_MPa: round(tauMpa, 2),
    temperatura_C: round(tempC, 1),
    fonte,
    foraFaixa,
  };
}

export function calcularCompressao(inp: MolaCompressaoInput): MolaCompressaoResult {
  const mat = obterMaterial(inp.materialChave);
  const { d, D, n, L0 } = inp;
  const De = D + d;
  const Di = D - d;
  const w = D / d;
  const nt = inp.nt && inp.nt > 0 ? inp.nt : n + (inp.fabricacao === "enrolada_a_frio" ? 2.0 : 1.5);

  let G = shearModulus(mat, inp.tempC);
  let E = youngModulus(mat, inp.tempC);
  const rmVal = inp.rmMpa && inp.rmMpa > 0 ? inp.rmMpa : (mat.rmMinMpa ?? null);
  if (rmVal !== null && mat.norma.includes("10270-3")) {
    const fator = Math.max(-1, Math.min(1, (1800 - rmVal) / 500));
    if (fator > 0) {
      E -= 6000 * fator;
      G -= 2000 * fator;
    }
  }

  const kBerg = (w + 0.5) / (w - 0.75);
  const kWahl = (4 * w - 1) / (4 * w - 4) + 0.615 / w;
  const R = (G * d ** 4) / (8 * D ** 3 * n);

  const modoTol = inp.classeTolFio === "auto" ? "AUTO" : inp.classeTolFio;
  const dMaxManualVal =
    inp.dMaxOverride && inp.dMaxOverride > 0
      ? inp.dMaxOverride
      : inp.dMax && inp.dMax > 0
        ? inp.dMax
        : undefined;
  const tolFioRes = resolverToleranciaFio(d, modoTol, dMaxManualVal);
  const dMax = tolFioRes.dMaxMm;
  const tolFio = {
    classe: tolFioRes.classe,
    tol_mm: tolFioRes.tolMm,
    d_min_mm: tolFioRes.dMinMm,
    d_max_mm: tolFioRes.dMaxMm,
    ovalizacao_max_mm: tolFioRes.tolMm,
    origem_d_max:
      tolFioRes.origem === "MANUAL"
        ? "manual"
        : tolFioRes.validada
          ? tolFioRes.classe
          : `estimativa (${tolFioRes.classe}); requer confirmação`,
  };

  const Lc =
    inp.fabricacao === "enrolada_a_frio"
      ? inp.extremidade === "fechada_retificada"
        ? nt * dMax
        : (nt + 1.5) * dMax
      : inp.extremidade === "fechada_retificada"
        ? (nt - 0.3) * dMax
        : (nt + 1.1) * dMax;

  let saCalculadoNorma =
    inp.fabricacao === "enrolada_a_frio"
      ? n * (0.0015 * (D ** 2 / d) + 0.1 * d)
      : 0.02 * n * (D + d);
  if (inp.regime === "dinamico") {
    saCalculadoNorma *= inp.fabricacao === "enrolada_a_frio" ? 1.5 : 2.0;
  }
  const Sa = inp.saOverride && inp.saOverride > 0 ? inp.saOverride : saCalculadoNorma;

  const Ln = Lc + Sa;
  const sc = L0 - Lc;
  const sn = L0 - Ln;

  const mPasso =
    inp.extremidade === "fechada_retificada" ? (sc + n * d) / n : (sc + (n + 1.5) * d) / n;
  const deltaDe = (0.1 * (mPasso ** 2 - 0.8 * mPasso * d - 0.2 * d ** 2)) / D;
  const massa = (((Math.PI / 4) * d ** 2 * (Math.PI * D * nt)) / 1e6) * mat.densidade;

  const ponto = (s: number): PontoOperacao => {
    const F = R * s;
    const tau = (8 * D * F) / (Math.PI * d ** 3);
    return {
      s_mm: round(s, 3),
      L_mm: round(L0 - s, 3),
      F_N: round(F, 2),
      tau_MPa: round(tau, 2),
      tau_k_MPa: round(kBerg * tau, 2),
      W_Nmm: round(0.5 * F * s, 2),
    };
  };

  const P1 = ponto(inp.s1);
  const P2 = ponto(inp.s2);
  const Pn = ponto(sn);
  const Pbl = ponto(sc);

  // Flambagem (EN 13906-1 Fig. 6)
  const rel = G / E;
  const termoFl = ((1 - rel) / (0.5 + rel)) * ((Math.PI * D) / (inp.assentamentoNu * L0)) ** 2;
  const sK = 1 - termoFl < 0 ? null : L0 * (0.5 / (1 - rel)) * (1 - Math.sqrt(1 - termoFl));
  const estavel = sK === null ? true : inp.s2 < sK;

  // Tolerâncias DIN 2095 / EN 15800
  const Q = FATOR_Q_DIN2095[inp.grauDIN2095];
  const e1 = (inp.grauDIN2095 === 1 ? 0.03 : inp.grauDIN2095 === 2 ? 0.05 : 0.08) * L0;
  const e2 = (inp.grauDIN2095 === 1 ? 0.015 : inp.grauDIN2095 === 2 ? 0.03 : 0.06) * De;
  const kf = -1 / (3 * n ** 2) + 8 / (5 * n) + 0.803;
  const w10 = w / 10;
  const aF = Math.max(
    0,
    65.92 * (d ** 3.3 / D ** 1.6) * (-0.84 * w10 ** 3 + 3.781 * w10 ** 2 - 4.244 * w10 + 2.274)
  );
  const A_L0 = R > 0 ? (aF * kf * Q) / R : 0;
  const A_F1 = P1.F_N > 0 ? (aF * kf + (1.5 * P1.F_N) / 100) * Q : 0;
  const A_F2 = P2.F_N > 0 ? (aF * kf + (1.5 * P2.F_N) / 100) * Q : 0;
  const A_Fn = Pn.F_N > 0 ? (aF * kf + (1.5 * Pn.F_N) / 100) * Q : 0;
  const A_D = toleranciaDiametroAD(D, w, inp.grauDIN2095);

  // Tensão admissível e FS
  let tauCZul: number | null = null;
  let origemTauCZul = "0,56 · Rm (EN 13906-1 §10.1.1)";
  if (inp.fabricacao === "enrolada_a_quente") {
    tauCZul = tauCZulQuenteEN10089(d);
    origemTauCZul = "EN 13906-1 Fig. 7 (a quente)";
  } else if (rmVal !== null) {
    tauCZul = 0.56 * rmVal;
  }

  const tauAdmBase =
    inp.tauAdm && inp.tauAdm > 0 ? inp.tauAdm : mat.tauAdmPadrao;
  const fsAlvo = Math.max(inp.fatorSeguranca, 1.0);
  const tauAdmEfetivo = tauAdmBase / fsAlvo;
  const fsReal = P2.tau_MPa > 0 ? round(tauAdmBase / P2.tau_MPa, 2) : null;

  // Frequência natural, relaxação e Goodman
  const feHz = ((3560 * d) / (n * D ** 2)) * Math.sqrt(G / mat.densidade);
  const relax = estimarRelaxacao48h(mat, inp.fabricacao, d, P2.tau_MPa, inp.tempC);

  let tauKO0: number;
  let tauKOMax: number;
  if (inp.shotPeened) {
    if (d <= 2) [tauKO0, tauKOMax] = [580, 840];
    else if (d <= 5) [tauKO0, tauKOMax] = [520, 720];
    else if (d <= 7) [tauKO0, tauKOMax] = [490, 660];
    else [tauKO0, tauKOMax] = [440, 620];
  } else {
    if (d <= 2) [tauKO0, tauKOMax] = [490, 840];
    else if (d <= 5) [tauKO0, tauKOMax] = [430, 720];
    else if (d <= 7) [tauKO0, tauKOMax] = [390, 660];
    else [tauKO0, tauKOMax] = [350, 620];
  }
  const tauKUJoelho = (tauKOMax - tauKO0) / 0.85;
  const tauKU = Math.min(P1.tau_k_MPa, P2.tau_k_MPa);
  const tauKO = Math.max(P1.tau_k_MPa, P2.tau_k_MPa);
  const limSup = tauKU <= tauKUJoelho ? tauKO0 + 0.85 * tauKU : tauKOMax;
  const aprovadoGoodman = tauKU >= 0 && tauKO <= limSup && tauKU <= tauKOMax;

  // Estimativa simplificada: mesmos pressupostos do Python; não constitui validação de vida.
  const nLimite = inp.fabricacao === "enrolada_a_quente" ? 2_000_000 : 10_000_000;
  let palmgrenMiner: MolaCompressaoResult["palmgrenMiner"] = null;
  if (inp.espectroCiclos?.length) {
    let dano = 0;
    const blocos = inp.espectroCiclos.map(([u, o, ciclos]) => {
      if (![u, o, ciclos].every(Number.isFinite) || u < 0 || o < u || ciclos < 0)
        throw new Error("Espectro inválido: use tensões não negativas, máxima ≥ mínima e ciclos não negativos.");
      const limite = u <= tauKUJoelho ? tauKO0 + 0.85 * u : tauKOMax;
      const amplitudeLimite = Math.max(limite - u, 1);
      const amplitude = Math.max(o - u, 0);
      const nAdmissivel = amplitude <= amplitudeLimite ? null : Math.max(1, nLimite * (amplitudeLimite / amplitude) ** 9);
      const parcial = nAdmissivel === null ? 0 : ciclos / nAdmissivel;
      dano += parcial;
      return { tau_kU: u, tau_kO: o, n_ciclos: ciclos, N_estimado: nAdmissivel === null ? null : Math.round(nAdmissivel), dano_parcial: round(parcial, 4) };
    });
    palmgrenMiner = { dano_total_D: round(dano, 4), aprovado: dano < 1, blocos };
  }

  const verificacaoTermica = verificarLimiteTermico(inp.tempC, mat);
  const verificacaoTensoes = verificarTensoesSeparadas({
    regime: inp.regime === "dinamico" ? "DINAMICO" : "ESTATICO",
    fabricacao: inp.fabricacao === "enrolada_a_quente" ? "QUENTE" : "FRIO",
    tau2: P2.tau_MPa,
    tauK1: P1.tau_k_MPa,
    tauK2: P2.tau_k_MPa,
    tauC: Pbl.tau_MPa,
    tauAdmRef: inp.tauAdm && inp.tauAdm > 0 ? inp.tauAdm : null,
    tauCZul,
    limiteFadigaOk: inp.regime === "dinamico" ? aprovadoGoodman : null,
    fsAlvo,
  });

  // Retífica EN 15800 §5.2
  const pressaoRetifica = R / d;
  let retificaStatus = "OK";
  const alertas: string[] = [];
  const avisos: string[] = [];
  if (!tolFioRes.validada) {
    avisos.push("Tolerância do fio estimada por fatores: confirme a tabela aplicável e o diâmetro máximo com a especificação do fio.");
  }
  if (verificacaoTensoes.statusResumo === "PENDENTE_DADOS") {
    avisos.push("Tensão nominal comparada a limite de referência: valide separadamente o critério de trabalho, a tensão corrigida e a condição em bloco.");
  }
  avisos.push("Goodman e Palmgren–Miner são estimativas simplificadas; não comprovam vida útil ou conformidade sem dados de fadiga do material e validação.");
  if (temperaturaForaCurva(mat, inp.tempC)) avisos.push("Temperatura fora da curva G(T): valor de extremidade mantido apenas para estimativa; forneça dados do material para validar.");
  if (relax.foraFaixa) avisos.push("Relaxação: dados insuficientes para o material, temperatura ou diâmetro; a estimativa não é aplicável.");
  if (!mat.curvaGTemp?.length && inp.tempC !== 20) avisos.push("G(T) usa aproximação linear sem faixa de validade documentada: confirme os dados do material.");
  if (palmgrenMiner && !palmgrenMiner.aprovado) alertas.push(`Dano acumulado estimado Palmgren–Miner D = ${palmgrenMiner.dano_total_D} ≥ 1; requer avaliação de fadiga.`);

  if (w < 4 || w > 20) alertas.push(`Índice w=${w.toFixed(2)} fora da faixa recomendada DIN 2095 (4 a 20).`);
  if (n < 2) alertas.push(`Espiras ativas n=${n} abaixo do mínimo DIN 2095 (n >= 2).`);
  if (P2.tau_MPa > tauAdmEfetivo) {
    alertas.push(
      `Tensão em L2 (${P2.tau_MPa} MPa) excede o limite com margem (${tauAdmEfetivo.toFixed(1)} MPa para FS = ${fsAlvo.toFixed(2)}).`
    );
  }
  if (inp.s2 > sn) alertas.push(`Curso s2=${inp.s2.toFixed(2)} mm ultrapassa o limite seguro sn=${sn.toFixed(2)} mm.`);
  if (!estavel && sK !== null) alertas.push(`Risco de flambagem: s2=${inp.s2.toFixed(2)} mm >= sK=${sK.toFixed(2)} mm.`);

  if (inp.extremidade === "fechada_retificada") {
    if (d < 0.3) {
      retificaStatus = "NÃO RECOMENDADA (d < 0,3 mm)";
      alertas.push("Fio < 0,3 mm: extremidades não devem ser retificadas (EN 15800 §5.2).");
    } else if (d <= 5.0 && pressaoRetifica < 0.03) {
      retificaStatus = `ALERTA (R/d = ${pressaoRetifica.toFixed(4)} < 0,03 N/mm²)`;
      alertas.push(`Retífica plana crítica: R/d = ${pressaoRetifica.toFixed(4)} N/mm² < 0,03 N/mm² (EN 15800 §5.2).`);
    } else if (d < 1.0 || w > 15.0) {
      retificaStatus = "OPCIONAL (d < 1 mm ou w > 15)";
    }
  }

  // Dilatação térmica
  const deltaT = inp.tempC - 20;
  const fatorDil = 1 + mat.alphaDilatacao * deltaT;
  const L0T = L0 * fatorDil;
  const DeT = De * fatorDil;
  const DiT = Di * fatorDil;

  if (inp.dhAlojamentoMm && inp.dhAlojamentoMm > 0 && DeT + deltaDe >= inp.dhAlojamentoMm) {
    alertas.push(
      `Risco de interferência no furo Dh (${inp.dhAlojamentoMm.toFixed(2)} mm): De a ${inp.tempC.toFixed(0)} °C + ΔDe = ${(DeT + deltaDe).toFixed(2)} mm.`
    );
  }
  if (inp.ddGuiaMm && inp.ddGuiaMm > 0 && DiT <= inp.ddGuiaMm) {
    alertas.push(
      `Risco de interferência no pino Dd (${inp.ddGuiaMm.toFixed(2)} mm): Di a ${inp.tempC.toFixed(0)} °C = ${DiT.toFixed(2)} mm.`
    );
  }

  // Carga transversal (§9.13)
  let cargaTransversal: MolaCompressaoResult["cargaTransversal"] = null;
  if (inp.forcaTransversalN > 0 && R > 0) {
    const lam = L0 / D;
    const xi = (L0 - P2.L_mm) / L0;
    if (xi > 1e-6 && xi < 0.999) {
      const tA = 0.5 + rel;
      const tB = rel + (1 - xi) / xi;
      const arg = lam * xi * Math.sqrt(tA * tB);
      const denom = xi - 1 + (1 / (lam * Math.sqrt(tA))) * Math.sqrt(tB) * Math.tan(arg);
      const eta = Math.abs(denom) < 1e-9 ? 1e6 : xi / denom;
      const RQ = eta * R;
      const sQ = RQ > 0 ? inp.forcaTransversalN / RQ : 0;
      const tauMax = (8 / (Math.PI * d ** 3)) * (P2.F_N * (D + sQ) + inp.forcaTransversalN * (P2.L_mm - d));
      const fqLim = P2.L_mm > 0 ? P2.F_N * ((D - sQ) / P2.L_mm) : 0;
      const apoioOk = inp.forcaTransversalN <= fqLim;
      cargaTransversal = {
        FQ_N: round(inp.forcaTransversalN, 2),
        eta: round(eta, 4),
        RQ_N_mm: round(RQ, 3),
        sQ_mm: round(sQ, 3),
        tau_max_MPa: round(tauMax, 2),
        tau_k_max_MPa: round(kBerg * tauMax, 2),
        FQ_lim_apoio_N: round(fqLim, 2),
        apoio_ok: apoioOk,
      };
      if (!apoioOk) {
        alertas.push(`Carga transversal FQ = ${inp.forcaTransversalN.toFixed(1)} N excede limite de apoio (${fqLim.toFixed(1)} N).`);
      }
      if (tauMax > tauAdmEfetivo) {
        alertas.push(`Tensão combinada τmax = ${tauMax.toFixed(1)} MPa excede τ_adm efetivo (${tauAdmEfetivo.toFixed(1)} MPa).`);
      }
    }
  }

  // Impacto (§9.15)
  const tauSt = inp.velocidadeImpactoMs > 0 ? inp.velocidadeImpactoMs * Math.sqrt(2e-3 * mat.densidade * G) : 0;
  if (tauSt > 0 && P2.tau_MPa + tauSt > tauAdmEfetivo) {
    alertas.push(`Tensão com impacto (τ2 + τSt = ${(P2.tau_MPa + tauSt).toFixed(1)} MPa) excede τ_adm efetivo.`);
  }

  // Shot-peening e corrosão
  const a0 = n > 0 ? (L0 - Lc) / n : 0;
  const peeningViavel = d > 1.0 && w < 15.0 && a0 > d;
  if (inp.shotPeened && !peeningViavel) {
    alertas.push(`Jateamento (shot-peening) fora da faixa recomendada (d > 1 mm, w < 15, a0 = ${a0.toFixed(2)} > d).`);
  }
  if (inp.ambienteCorrosivo) {
    alertas.push("Ambiente corrosivo: curvas de Goodman não se aplicam sem proteção superficial (EN 13906-1 §6.8.2).");
  }

  return {
    projeto: inp.nomeProjeto,
    material: mat,
    temperatura_C: inp.tempC,
    massa_kg: round(massa, 4),
    geometria: {
      d_mm: d,
      D_mm: D,
      De_mm: round(De, 2),
      Di_mm: round(Di, 2),
      n,
      nt: round(nt, 2),
      w: round(w, 3),
      L0_mm: L0,
      Lc_mm: round(Lc, 2),
      Sa_mm: round(Sa, 2),
      Ln_mm: round(Ln, 2),
      sc_mm: round(sc, 2),
      sn_mm: round(sn, 2),
      delta_De_mm: round(deltaDe, 3),
    },
    constantes: {
      G_MPa: round(G, 1),
      E_MPa: round(E, 1),
      R_N_mm: round(R, 3),
      k_bergstrasser: round(kBerg, 4),
      k_wahl: round(kWahl, 4),
    },
    pontos: { P1, P2, Pn, Pbl },
    flambagem: {
      nu: inp.assentamentoNu,
      lambda_nu: round((inp.assentamentoNu * L0) / D, 3),
      s2_sobre_L0: round(inp.s2 / L0, 4),
      sK_mm: sK !== null ? round(sK, 2) : null,
      estavel,
    },
    tolerancias: {
      Q,
      k_f: round(kf, 4),
      a_F: round(aF, 4),
      A_D_mm: A_D,
      A_L0_mm: round(A_L0, 3),
      A_F1_N: round(A_F1, 2),
      A_F2_N: round(A_F2, 2),
      A_Fn_N: round(A_Fn, 2),
      e1_max_mm: round(e1, 3),
      e2_max_mm: round(e2, 3),
    },
    toleranciaFio: tolFio,
    retifica: { R_sobre_d_N_mm2: round(pressaoRetifica, 4), status: retificaStatus },
    dilatacao: {
      alpha_1_C: mat.alphaDilatacao,
      delta_T_C: round(deltaT, 1),
      L0_T_mm: round(L0T, 3),
      De_T_mm: round(DeT, 3),
      Di_T_mm: round(DiT, 3),
    },
    frequenciaNaturalHz: round(feHz, 2),
    relaxacao48h: relax,
    goodman: {
      tau_kU_MPa: round(tauKU, 2),
      tau_kO_MPa: round(tauKO, 2),
      tau_kh_MPa: round(tauKO - tauKU, 2),
      limite_tau_kO_MPa: round(limSup, 2),
      tau_kO_0_MPa: tauKO0,
      tau_kO_max_MPa: tauKOMax,
      tau_kU_joelho_MPa: round(tauKUJoelho, 2),
      aprovado_vida_infinita: aprovadoGoodman,
    },
    cargaTransversal,
    tensaoImpactoMPa: round(tauSt, 2),
    shotPeening: { viavel: peeningViavel, a0_mm: round(a0, 2) },
    nLimiteVidaInfinita: inp.fabricacao === "enrolada_a_quente" ? 2_000_000 : 10_000_000,
    tauAdmMPa: round(tauAdmBase, 2),
    tauAdmEfetivoMPa: round(tauAdmEfetivo, 2),
    tauCZulMPa: tauCZul !== null ? round(tauCZul, 2) : null,
    origemTauCZul,
    fsAlvo: round(fsAlvo, 2),
    fsReal,
    verificacaoTermica,
    verificacaoTensoes,
    palmgrenMiner,
    avisos,
    alertas,
  };
}

function avisosMaterial(mat: MaterialMola, tempC: number): string[] {
  const avisos = ["Resultado preliminar: confirme material, propriedades e critérios de projeto aplicáveis."];
  if (temperaturaForaCurva(mat, tempC)) avisos.push("Temperatura fora da curva G(T): valor de extremidade usado apenas como estimativa.");
  if (!mat.curvaGTemp?.length && tempC !== 20) avisos.push("Propriedades térmicas usam aproximação linear sem faixa de validade documentada.");
  return avisos;
}

// --- Tração (EN 13906-2) ---
export function calcularTracao(inp: {
  nomeProjeto: string;
  materialChave: string;
  d: number;
  D: number;
  n: number;
  L0: number;
  F0: number;
  sTrabalho: number;
  tempC: number;
}) {
  const mat = obterMaterial(inp.materialChave);
  const w = inp.D / inp.d;
  const G = shearModulus(mat, inp.tempC);
  const k = (w + 0.5) / (w - 0.75);
  const R = (G * inp.d ** 4) / (8 * inp.D ** 3 * inp.n);
  const Fmax = inp.F0 + R * inp.sTrabalho;
  const tau0 = (8 * inp.D * inp.F0) / (Math.PI * inp.d ** 3);
  const tauMax = (8 * inp.D * Fmax) / (Math.PI * inp.d ** 3);
  const kGancho = (4 * w ** 2 - w - 1) / (4 * w * (w - 1));
  const sigmaGancho = (kGancho * 16 * inp.D * Fmax) / (Math.PI * inp.d ** 3);
  const alertas: string[] = [];
  if (w < 4 || w > 20) alertas.push(`Índice w=${w.toFixed(2)} fora da faixa usual (4 a 20).`);
  if (tauMax > mat.tauAdmPadrao) alertas.push(`Tensão nominal (${tauMax.toFixed(1)} MPa) > τ_adm (${mat.tauAdmPadrao} MPa).`);
  return {
    tipo: "Tração",
    projeto: inp.nomeProjeto,
    material: mat.nome,
    avisos: avisosMaterial(mat, inp.tempC),
    G_MPa: round(G, 1),
    R_N_mm: round(R, 3),
    w: round(w, 3),
    F0_N: round(inp.F0, 2),
    F_max_N: round(Fmax, 2),
    L_max_mm: round(inp.L0 + inp.sTrabalho, 2),
    tau_0_MPa: round(tau0, 2),
    tau_max_MPa: round(tauMax, 2),
    tau_k_max_MPa: round(k * tauMax, 2),
    sigma_gancho_MPa: round(sigmaGancho, 2),
    alertas,
  };
}

// --- Torção (EN 13906-3) ---
export function calcularTorcao(inp: {
  nomeProjeto: string;
  materialChave: string;
  d: number;
  D: number;
  n: number;
  anguloGraus: number;
  bracoMm: number;
  tempC: number;
}) {
  const mat = obterMaterial(inp.materialChave);
  const w = inp.D / inp.d;
  const E = youngModulus(mat, inp.tempC);
  const Rrad = (E * inp.d ** 4) / (64 * inp.D * inp.n);
  const Rgrau = Rrad * (Math.PI / 180);
  const momento = Rrad * ((inp.anguloGraus * Math.PI) / 180);
  const forcaBraco = inp.bracoMm > 0 ? momento / inp.bracoMm : 0;
  const ki = (4 * w ** 2 - w - 1) / (4 * w * (w - 1));
  const sigmaNom = (32 * momento) / (Math.PI * inp.d ** 3);
  const sigmaMax = ki * sigmaNom;
  const alertas: string[] = [];
  if (sigmaMax > mat.sigmaAdmPadrao) {
    alertas.push(`Tensão de flexão (${sigmaMax.toFixed(1)} MPa) > σ_adm (${mat.sigmaAdmPadrao} MPa).`);
  }
  return {
    tipo: "Torção",
    projeto: inp.nomeProjeto,
    material: mat.nome,
    avisos: avisosMaterial(mat, inp.tempC),
    E_MPa: round(E, 1),
    R_Nmm_grau: round(Rgrau, 3),
    w: round(w, 3),
    momento_Nmm: round(momento, 2),
    forca_braco_N: round(forcaBraco, 2),
    sigma_nom_MPa: round(sigmaNom, 2),
    sigma_max_MPa: round(sigmaMax, 2),
    k_interno: round(ki, 4),
    alertas,
  };
}

// --- Mola Prato / Belleville (DIN 2092 / DIN 2093) ---
export function calcularPrato(inp: {
  nomeProjeto: string;
  materialChave: string;
  De: number;
  Di: number;
  t: number;
  h0: number;
  s: number;
  serieEmp: number;
  paraleloEmp: number;
  tempC: number;
  serieNorma: SerieMolaPrato;
}) {
  const mat = obterMaterial(inp.materialChave);
  const E = youngModulus(mat, inp.tempC);
  const delta = inp.De / inp.Di;
  const lnD = Math.log(delta);
  const c1 = (1 / Math.PI) * ((delta - 1) / delta) ** 2 / ((delta + 1) / (delta - 1) - 2 / lnD);
  const c2 = (1 / Math.PI) * (6 / lnD) * ((delta - 1) / lnD - 1);
  const c3 = (1 / Math.PI) * (6 / lnD) * ((delta - 1) / 2);

  const forcaEm = (sPrato: number) => {
    const fator = ((4 * E) / (1 - mat.poisson ** 2)) * (inp.t ** 4 / (c1 * inp.De ** 2));
    const st = sPrato / inp.t;
    const ht = inp.h0 / inp.t;
    return fator * st * ((ht - st) * (ht - 0.5 * st) + 1);
  };

  const fPrato = forcaEm(inp.s);
  const fConj = fPrato * inp.paraleloEmp;
  const sConj = inp.s * inp.serieEmp;
  const fatorSig = ((4 * E) / (1 - mat.poisson ** 2)) * (inp.t ** 2 / (c1 * inp.De ** 2));
  const st = inp.s / inp.t;
  const ht = inp.h0 / inp.t;
  const sigmaOm = -fatorSig * st * (c2 * (ht - 0.5 * st) + c3);
  const sigmaUm = -fatorSig * st * (c2 * (ht - 0.5 * st) - c3);

  const razao = inp.h0 / inp.t;
  const perfilCurva =
    razao <= 0.5
      ? "Quase linear (típico Série A)"
      : razao <= 1.0
        ? "Moderadamente degressiva (típico Série B)"
        : razao < Math.SQRT2
          ? "Fortemente degressiva (típico Série C)"
          : "Com trecho de rigidez negativa (snapping / inversão)";

  const alertas: string[] = [];
  if (inp.s > inp.h0) alertas.push(`Deflexão (${inp.s.toFixed(2)} mm) excede h0=${inp.h0.toFixed(2)} mm.`);
  if (Math.max(Math.abs(sigmaOm), Math.abs(sigmaUm)) > mat.sigmaAdmPadrao) {
    alertas.push("Tensão calculada no prato excede σ_adm.");
  }

  return {
    tipo: "Mola Prato (Belleville)",
    projeto: inp.nomeProjeto,
    material: mat.nome,
    avisos: avisosMaterial(mat, inp.tempC),
    serie: inp.serieNorma,
    razao_h0_t: round(razao, 3),
    perfil_curva: perfilCurva,
    E_MPa: round(E, 1),
    F_prato_N: round(fPrato, 2),
    F_conjunto_N: round(fConj, 2),
    s_conjunto_mm: round(sConj, 2),
    sigma_superior_MPa: round(sigmaOm, 2),
    sigma_inferior_MPa: round(sigmaUm, 2),
    forcaEm,
    alertas,
  };
}
