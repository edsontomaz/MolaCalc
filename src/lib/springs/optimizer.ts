import { BANCO_MATERIAIS, shearModulus } from "./materials";
import { calcularCompressao, MolaCompressaoResult } from "./engine";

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
  objetivo: "massa" | "tensao";
  fatorSeguranca: number;
  usarBitolaComercial: boolean;
}): OtimizacaoOutput | null {
  const mat = BANCO_MATERIAIS[params.materialChave] ?? BANCO_MATERIAIS.NIMONIC_90;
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
      // R = F2 / s2 = G * d^4 / (8 * D^3 * n)  =>  n = G * d^4 * s2 / (8 * D^3 * F2)
      const n = (G * d ** 4 * params.s2) / (8 * D ** 3 * params.F2Alvo);
      if (n < 2.5 || n > 20) continue;

      const nt = n + 2.0;
      const dMax = d * (d <= 0.8 ? 1.01 : d <= 10 ? 1.015 : 1.021);
      const Lc = nt * dMax;
      const Sa = n * (0.0015 * (D ** 2 / d) + 0.1 * d);
      const L0 = Math.ceil((Lc + Sa + params.s2 + 1.5) * 2) / 2;
      if (L0 > 350) continue;

      const res = calcularCompressao({
        nomeProjeto: `Otimizada (d = ${d.toFixed(2)} mm)`,
        materialChave: params.materialChave,
        d,
        D: Math.round(D * 100) / 100,
        n: Math.round(n * 100) / 100,
        L0,
        tempC: params.tempC,
        s1: 0,
        s2: params.s2,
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

      if (res.alertas.length > 0) continue;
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
