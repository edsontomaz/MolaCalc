import { obterMaterial, shearModulus, youngModulus } from "./materials";
import {
  calcularCompressao,
  calcularPrato,
  calcularTorcao,
  calcularTracao,
  MolaCompressaoResult,
} from "./engine";

export const BITOLAS_COMERCIAIS_MM = [
  0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.5, 1.6, 1.8, 2.0, 2.2, 2.5, 2.8, 3.0, 3.2, 3.5, 3.6,
  4.0, 4.2, 4.5, 4.8, 5.0, 5.5, 5.6, 6.0, 6.3, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0,
  12.0, 12.5, 13.0, 14.0, 15.0, 16.0,
];

export interface OtimizacaoOutput {
  sucesso: boolean;
  d_comercial_mm: number;
  resultado: MolaCompressaoResult;
}

/**
 * Busca determinística rápida em TypeScript sobre a grade de bitolas comerciais (ou fina)
 * e índice w = D/d (4..20), resolvendo n analiticamente para atingir exatamente F2_alvo em s2
 * e minimizando massa ou tensão respeitando FS, folga segura e flambagem.
 */
export function otimizarMolaCompressaoTS(params: {
  materialChave: string;
  tempC: number;
  F2Alvo: number;
  s2: number;
  F1Alvo?: number;
  cursoOpH?: number;
  objetivo: "massa" | "tensao";
  fatorSeguranca: number;
  usarBitolaComercial: boolean;
}): OtimizacaoOutput | null {
  const mat = obterMaterial(params.materialChave);
  const usarDoisPontos =
    (params.F1Alvo ?? 0) > 0 &&
    (params.cursoOpH ?? 0) > 0 &&
    params.F2Alvo > (params.F1Alvo ?? 0);

  if (!Number.isFinite(params.F2Alvo) || params.F2Alvo <= 0) return null;
  if (!usarDoisPontos && (!Number.isFinite(params.s2) || params.s2 <= 0)) return null;

  const rAlvo = usarDoisPontos
    ? (params.F2Alvo - params.F1Alvo!) / params.cursoOpH!
    : params.F2Alvo / params.s2;
  const s1Alvo = usarDoisPontos ? params.F1Alvo! / rAlvo : 0;
  const s2Alvo = usarDoisPontos ? s1Alvo + params.cursoOpH! : params.s2;
  if (!Number.isFinite(rAlvo) || rAlvo <= 0 || !Number.isFinite(s2Alvo) || s2Alvo <= 0) return null;

  const G = shearModulus(mat, params.tempC);
  const dList = params.usarBitolaComercial
    ? BITOLAS_COMERCIAIS_MM
    : Array.from({ length: 151 }, (_, i) => 1.0 + i * 0.1);

  let melhor: MolaCompressaoResult | null = null;
  let melhorScore = Number.POSITIVE_INFINITY;

  for (const d of dList) {
    for (let w = 4.2; w <= 19.5; w += 0.3) {
      const D = d * w;
      if (D < 10 || D > 160) continue;
      // R = G * d^4 / (8 * D^3 * n)  =>  n = G * d^4 / (8 * D^3 * rAlvo)
      const n = (G * d ** 4) / (8 * D ** 3 * rAlvo);
      if (n < 2.5 || n > 20) continue;

      const nt = n + 2.0;
      const dMax = d * (d <= 0.8 ? 1.01 : d <= 10 ? 1.015 : 1.021);
      const Lc = nt * dMax;
      const Sa = n * (0.0015 * (D ** 2 / d) + 0.1 * d);
      const L0 = Math.ceil((Lc + Sa + s2Alvo + 1.5) * 2) / 2;
      if (L0 > 350) continue;

      const res = calcularCompressao({
        nomeProjeto: `Otimizada (d = ${d.toFixed(2)} mm)`,
        materialChave: params.materialChave,
        d,
        D: Math.round(D * 100) / 100,
        n: Math.round(n * 100) / 100,
        L0,
        tempC: params.tempC,
        s1: Math.round(s1Alvo * 100) / 100,
        s2: Math.round(s2Alvo * 100) / 100,
        fabricacao: "enrolada_a_frio",
        extremidade: "fechada_retificada",
        regime: "estatico",
        grauDIN2095: 2,
        assentamentoNu: 0.5,
        fatorSeguranca: params.fatorSeguranca,
        classeTolFio: "auto",
        forcaTransversalN: 0,
        velocidadeImpactoMs: 0,
        shotPeened: false,
        ambienteCorrosivo: false,
      });

      // Arredondamento de D e n muda a força: verificar novamente o alvo.
      if (res.alertas.length > 0 || Math.abs(res.pontos.P2.F_N - params.F2Alvo) > Math.abs(params.F2Alvo) * 0.01) continue;
      const metrica = params.objetivo === "massa" ? res.massa_kg : res.pontos.P2.tau_MPa;
      if (metrica < melhorScore) {
        melhorScore = metrica;
        melhor = res;
      }
    }
  }

  if (!melhor) return null;
  return {
    sucesso: true,
    d_comercial_mm: melhor.geometria.d_mm,
    resultado: melhor,
  };
}

function massaEspiralAprox(d: number, D: number, nTotal: number, densidadeKgDm3: number): number {
  const volMm3 = Math.PI * D * nTotal * (Math.PI * (d ** 2) / 4.0);
  return Math.round(volMm3 * (densidadeKgDm3 * 1e-6) * 10000) / 10000;
}

// =============================================================================
// 1. OTIMIZAÇÃO — MOLA DE TRAÇÃO (EN 13906-2)
// =============================================================================
export interface OtimizacaoTracaoOutput {
  sucesso: boolean;
  d_mm: number;
  D_mm: number;
  n: number;
  L0_mm: number;
  massa_kg: number;
  resultado: ReturnType<typeof calcularTracao>;
}

export function otimizarMolaTracaoTS(params: {
  materialChave: string;
  tempC: number;
  FmaxAlvoN: number;
  sTrabalhoMm: number;
  F0N: number;
  objetivo: "massa" | "tensao";
  fatorSeguranca: number;
  usarBitolaComercial: boolean;
}): OtimizacaoTracaoOutput | null {
  const mat = obterMaterial(params.materialChave);
  const G = shearModulus(mat, params.tempC);
  const tauLim = mat.tauAdmPadrao / Math.max(params.fatorSeguranca, 1.0);
  const RAlvo = (params.FmaxAlvoN - params.F0N) / Math.max(params.sTrabalhoMm, 1e-6);
  if (RAlvo <= 0) return null;

  const dList = params.usarBitolaComercial
    ? BITOLAS_COMERCIAIS_MM
    : Array.from({ length: 156 }, (_, i) => 0.5 + i * 0.1);

  let melhor: OtimizacaoTracaoOutput | null = null;
  let melhorScore = Number.POSITIVE_INFINITY;

  for (const d of dList) {
    for (let w = 4.2; w <= 19.5; w += 0.3) {
      const D = Math.round(d * w * 100) / 100;
      if (D < 6 || D > 160) continue;
      const n = (G * d ** 4) / (8 * D ** 3 * RAlvo);
      if (n < 3 || n > 40) continue;

      const nRound = Math.round(n * 100) / 100;
      const L0 = Math.round(((nRound + 1) * d + 2 * D) * 10) / 10;
      const res = calcularTracao({
        nomeProjeto: `Otimizada Tração (d=${d} mm)`,
        materialChave: params.materialChave,
        d,
        D,
        n: nRound,
        L0,
        F0: params.F0N,
        sTrabalho: params.sTrabalhoMm,
        tempC: params.tempC,
      });

      if (res.tau_k_max_MPa > tauLim) continue;
      const massa = massaEspiralAprox(d, D, nRound + 2, mat.densidade);
      const metrica = params.objetivo === "massa" ? massa : Math.max(res.tau_k_max_MPa, res.sigma_gancho_MPa);
      if (metrica < melhorScore) {
        melhorScore = metrica;
        melhor = {
          sucesso: true,
          d_mm: d,
          D_mm: D,
          n: nRound,
          L0_mm: L0,
          massa_kg: massa,
          resultado: res,
        };
      }
    }
  }
  return melhor;
}

// =============================================================================
// 2. OTIMIZAÇÃO — MOLA DE TORÇÃO (EN 13906-3)
// =============================================================================
export interface OtimizacaoTorcaoOutput {
  sucesso: boolean;
  d_mm: number;
  D_mm: number;
  n: number;
  massa_kg: number;
  resultado: ReturnType<typeof calcularTorcao>;
}

export function otimizarMolaTorcaoTS(params: {
  materialChave: string;
  tempC: number;
  momentoAlvoNmm: number;
  anguloGraus: number;
  bracoMm: number;
  objetivo: "massa" | "tensao";
  fatorSeguranca: number;
  usarBitolaComercial: boolean;
}): OtimizacaoTorcaoOutput | null {
  const mat = obterMaterial(params.materialChave);
  const E = youngModulus(mat, params.tempC);
  const sigmaLim = mat.sigmaAdmPadrao / Math.max(params.fatorSeguranca, 1.0);
  const angRad = (Math.max(params.anguloGraus, 1e-3) * Math.PI) / 180;
  const RradAlvo = params.momentoAlvoNmm / angRad;
  if (RradAlvo <= 0) return null;

  const dList = params.usarBitolaComercial
    ? BITOLAS_COMERCIAIS_MM
    : Array.from({ length: 156 }, (_, i) => 0.5 + i * 0.1);

  let melhor: OtimizacaoTorcaoOutput | null = null;
  let melhorScore = Number.POSITIVE_INFINITY;

  for (const d of dList) {
    for (let w = 4.2; w <= 19.5; w += 0.3) {
      const D = Math.round(d * w * 100) / 100;
      if (D < 6 || D > 160) continue;
      const n = (E * d ** 4) / (64 * D * RradAlvo);
      if (n < 2 || n > 40) continue;

      const nRound = Math.round(n * 100) / 100;
      const res = calcularTorcao({
        nomeProjeto: `Otimizada Torção (d=${d} mm)`,
        materialChave: params.materialChave,
        d,
        D,
        n: nRound,
        anguloGraus: params.anguloGraus,
        bracoMm: params.bracoMm,
        tempC: params.tempC,
      });

      if (res.sigma_max_MPa > sigmaLim) continue;
      const massa = massaEspiralAprox(d, D, nRound, mat.densidade);
      const metrica = params.objetivo === "massa" ? massa : res.sigma_max_MPa;
      if (metrica < melhorScore) {
        melhorScore = metrica;
        melhor = {
          sucesso: true,
          d_mm: d,
          D_mm: D,
          n: nRound,
          massa_kg: massa,
          resultado: res,
        };
      }
    }
  }
  return melhor;
}

// =============================================================================
// 3. OTIMIZAÇÃO — MOLA PRATO (DIN 2092 / 2093) — Busca discreta em catálogo
// =============================================================================
export const CATALOGO_PRATOS_DIN2093: Array<[number, number, number, number]> = [
  [20.0, 10.2, 1.0, 0.55],
  [25.0, 12.2, 1.5, 0.55],
  [31.5, 16.3, 1.75, 0.7],
  [40.0, 20.4, 2.0, 0.9],
  [50.0, 25.4, 2.5, 1.25],
  [63.0, 31.0, 3.0, 1.8],
  [80.0, 40.5, 3.0, 2.2],
  [80.0, 40.5, 4.0, 2.2],
  [100.0, 51.0, 4.0, 2.8],
  [100.0, 51.0, 5.0, 2.8],
];

export interface CandidatoPrato {
  De_mm: number;
  Di_mm: number;
  t_mm: number;
  h0_mm: number;
  nS: number;
  nP: number;
  arranjo: string;
  total_pratos: number;
  s_prato_mm: number;
  F_conjunto_N: number;
  erro_forca_pct: number;
  sigma_pico_MPa: number;
  L0_pilha_mm: number;
  resultado: ReturnType<typeof calcularPrato>;
}

export interface OtimizacaoPratoOutput {
  sucesso: boolean;
  mensagem: string;
  melhor: CandidatoPrato | null;
  ranking: CandidatoPrato[];
}

export function otimizarMolaPratoTS(params: {
  materialChave: string;
  tempC: number;
  FAlvoN: number;
  sTotalAlvoMm: number;
  maxSerie?: number;
  maxParalelo?: number;
  DeMaxMm?: number | null;
  toleranciaForcaPct?: number;
}): OtimizacaoPratoOutput {
  const maxS = params.maxSerie ?? 8;
  const maxP = params.maxParalelo ?? 4;
  const tolPct = params.toleranciaForcaPct ?? 15.0;
  const candidatos: CandidatoPrato[] = [];

  for (const [De, Di, t, h0] of CATALOGO_PRATOS_DIN2093) {
    if (params.DeMaxMm && params.DeMaxMm > 0 && De > params.DeMaxMm) continue;

    for (let nS = 1; nS <= maxS; nS++) {
      const sPrato = params.sTotalAlvoMm / nS;
      if (sPrato > 0.95 * h0) continue;

      for (let nP = 1; nP <= maxP; nP++) {
        const res = calcularPrato({
          nomeProjeto: `DIN 2093 ${De}×${Di}×${t} (${nS}S×${nP}P)`,
          materialChave: params.materialChave,
          De,
          Di,
          t,
          h0,
          s: sPrato,
          serieEmp: nS,
          paraleloEmp: nP,
          tempC: params.tempC,
          serieNorma: h0 / t <= 0.5 ? "A" : h0 / t <= 1.0 ? "B" : "C",
        });

        const okTensao = !res.alertas.some((a) => a.includes("σ_adm") || a.includes("sigma_adm"));
        if (!okTensao) continue;

        const erroPct = (Math.abs(res.F_conjunto_N - params.FAlvoN) / Math.max(params.FAlvoN, 1e-6)) * 100;
        const sigmaPico = Math.max(Math.abs(res.sigma_superior_MPa), Math.abs(res.sigma_inferior_MPa));

        candidatos.push({
          De_mm: De,
          Di_mm: Di,
          t_mm: t,
          h0_mm: h0,
          nS,
          nP,
          arranjo: `${nS}S × ${nP}P`,
          total_pratos: nS * nP,
          s_prato_mm: Math.round(sPrato * 1000) / 1000,
          F_conjunto_N: res.F_conjunto_N,
          erro_forca_pct: Math.round(erroPct * 100) / 100,
          sigma_pico_MPa: Math.round(sigmaPico * 10) / 10,
          L0_pilha_mm: Math.round(nS * (h0 + nP * t) * 100) / 100,
          resultado: res,
        });
      }
    }
  }

  const aprovados = candidatos.filter((c) => c.erro_forca_pct <= tolPct);
  const ranking = (aprovados.length > 0 ? aprovados : candidatos).sort(
    (a, b) => a.erro_forca_pct - b.erro_forca_pct || a.total_pratos - b.total_pratos || a.sigma_pico_MPa - b.sigma_pico_MPa
  );

  return {
    sucesso: aprovados.length > 0,
    melhor: ranking[0] ?? null,
    ranking: ranking.slice(0, 10),
    mensagem:
      aprovados.length > 0
        ? `${aprovados.length} combinações dentro de ±${tolPct}% da força alvo.`
        : "Nenhuma combinação dentro da tolerância de força; exibindo as mais próximas sem exceder σ_adm.",
  };
}
