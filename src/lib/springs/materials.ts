export interface MaterialMola {
  chave: string;
  nome: string;
  norma: string;
  e20: number; // MPa
  g20: number; // MPa
  densidade: number; // kg/dm³
  fatorTempR: number; // 1/°C
  tauAdmPadrao: number; // MPa
  sigmaAdmPadrao: number; // MPa
  poisson: number;
  rmMinMpa?: number;
  alphaDilatacao: number; // 1/°C
  curvaGTemp?: Array<[number, number]>;
  tempMinRecomendadaC?: number;
  tempMaxRecomendadaC?: number;
  composicaoPct?: Record<string, string>;
  observacao?: string;
}

export function shearModulus(mat: MaterialMola, tempC: number): number {
  if (mat.curvaGTemp && mat.curvaGTemp.length > 0) {
    const pts = [...mat.curvaGTemp].sort((a, b) => a[0] - b[0]);
    if (tempC <= pts[0][0]) return pts[0][1];
    if (tempC >= pts[pts.length - 1][0]) return pts[pts.length - 1][1];
    for (let i = 0; i < pts.length - 1; i++) {
      const [t0, g0] = pts[i];
      const [t1, g1] = pts[i + 1];
      if (t0 <= tempC && tempC <= t1) {
        return g0 + ((g1 - g0) * (tempC - t0)) / (t1 - t0);
      }
    }
  }
  return mat.g20 * (1.0 - mat.fatorTempR * (tempC - 20.0));
}

export function youngModulus(mat: MaterialMola, tempC: number): number {
  const gT = shearModulus(mat, tempC);
  return mat.e20 * (gT / mat.g20);
}

export const BANCO_MATERIAIS: Record<string, MaterialMola> = {
  EN_10270_1_SH: {
    chave: "EN_10270_1_SH",
    nome: "Aço Mola EN 10270-1 (SH/DH)",
    norma: "EN 10270-1",
    e20: 206_000,
    g20: 81_500,
    densidade: 7.85,
    fatorTempR: 0.25e-3,
    tauAdmPadrao: 885.87,
    sigmaAdmPadrao: 1250,
    poisson: 0.3,
    alphaDilatacao: 12.0e-6,
    tempMaxRecomendadaC: 80,
  },
  EN_10270_2_VD: {
    chave: "EN_10270_2_VD",
    nome: "Aço Mola Temperado em Óleo EN 10270-2",
    norma: "EN 10270-2",
    e20: 206_000,
    g20: 79_500,
    densidade: 7.85,
    fatorTempR: 0.25e-3,
    tauAdmPadrao: 800,
    sigmaAdmPadrao: 1150,
    poisson: 0.3,
    alphaDilatacao: 12.0e-6,
    tempMaxRecomendadaC: 160,
  },
  EN_10270_3_14462: {
    chave: "EN_10270_3_14462",
    nome: "Inox Duplex X2CrNiMoN22-5-3 (1.4462, cond. HT)",
    norma: "EN 10270-3",
    e20: 205_000,
    g20: 79_000,
    densidade: 7.85,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 700,
    sigmaAdmPadrao: 1000,
    poisson: 0.3,
    alphaDilatacao: 16.0e-6,
    tempMaxRecomendadaC: 250,
  },
  EN_10270_3_14568: {
    chave: "EN_10270_3_14568",
    nome: "Inox X7CrNiAl17-7 (1.4568, cond. HT)",
    norma: "EN 10270-3",
    e20: 200_000,
    g20: 78_000,
    densidade: 7.85,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 720,
    sigmaAdmPadrao: 1050,
    poisson: 0.3,
    alphaDilatacao: 16.0e-6,
    tempMaxRecomendadaC: 300,
  },
  NIMONIC_90: {
    chave: "NIMONIC_90",
    nome: "Nimonic 90 (Vapor / Alta Temperatura)",
    norma: "Curva de referência / DIN 2089",
    e20: 210_000,
    g20: 82_500,
    densidade: 8.18,
    fatorTempR: 0,
    tauAdmPadrao: 500,
    sigmaAdmPadrao: 780,
    poisson: 0.3,
    alphaDilatacao: 13.4e-6,
    tempMaxRecomendadaC: 500,
    curvaGTemp: [
      [20, 82_500],
      [300, 75_500],
      [500, 71_000],
    ],
  },
  EN_10089: {
    chave: "EN_10089",
    nome: "Aço Mola Enrolado a Quente EN 10089",
    norma: "EN 13906-1 / EN 10089",
    e20: 206_000,
    g20: 78_500,
    densidade: 7.85,
    fatorTempR: 0.25e-3,
    tauAdmPadrao: 750,
    sigmaAdmPadrao: 1100,
    poisson: 0.3,
    alphaDilatacao: 12.0e-6,
    tempMaxRecomendadaC: 120,
  },
  EN_10270_3_14310: {
    chave: "EN_10270_3_14310",
    nome: "Inox X10CrNi18-8 (1.4310, cond. HT)",
    norma: "EN 10270-3",
    e20: 185_000,
    g20: 73_000,
    densidade: 7.85,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 680,
    sigmaAdmPadrao: 980,
    poisson: 0.3,
    alphaDilatacao: 16.0e-6,
    tempMaxRecomendadaC: 250,
  },
  EN_10270_3_14401: {
    chave: "EN_10270_3_14401",
    nome: "Inox X5CrNiMo17-12-2 (1.4401, cond. HT)",
    norma: "EN 10270-3",
    e20: 180_000,
    g20: 71_000,
    densidade: 7.85,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 650,
    sigmaAdmPadrao: 950,
    poisson: 0.3,
    alphaDilatacao: 16.0e-6,
    tempMaxRecomendadaC: 250,
  },
  EN_10270_3_14539: {
    chave: "EN_10270_3_14539",
    nome: "Inox X1NiCrMoCu25-20-5 (1.4539, cond. HT)",
    norma: "EN 10270-3",
    e20: 185_000,
    g20: 71_000,
    densidade: 7.85,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 620,
    sigmaAdmPadrao: 900,
    poisson: 0.3,
    alphaDilatacao: 16.0e-6,
    tempMaxRecomendadaC: 250,
  },
  EN_12166_CUSN6: {
    chave: "EN_12166_CUSN6",
    nome: "Bronze Fosforoso CuSn6 R950",
    norma: "EN 12166",
    e20: 115_000,
    g20: 42_000,
    densidade: 8.73,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 400,
    sigmaAdmPadrao: 600,
    poisson: 0.34,
    alphaDilatacao: 17.5e-6,
    tempMaxRecomendadaC: 100,
  },
  EN_12166_CUBE2: {
    chave: "EN_12166_CUBE2",
    nome: "Cobre-Berílio CuBe2",
    norma: "EN 12166",
    e20: 120_000,
    g20: 47_000,
    densidade: 8.8,
    fatorTempR: 0.4e-3,
    tauAdmPadrao: 520,
    sigmaAdmPadrao: 780,
    poisson: 0.3,
    alphaDilatacao: 17.5e-6,
    tempMaxRecomendadaC: 150,
  },
  SAE_5160: {
    chave: "SAE_5160",
    nome: "SAE 5160 (Aço-Mola Cr — ASTM A29 / A322)",
    norma: "SAE J404 / ASTM A29/A29M-20 / ASTM A322 (ref. EN 10089)",
    e20: 206_000,
    g20: 78_500,
    densidade: 7.85,
    fatorTempR: 0.25e-3,
    tauAdmPadrao: 750,
    sigmaAdmPadrao: 1100,
    poisson: 0.3,
    alphaDilatacao: 11.5e-6,
    tempMaxRecomendadaC: 120,
    composicaoPct: {
      C: "0.56-0.64",
      Mn: "0.75-1.00",
      P: "≤0.035",
      S: "≤0.040",
      Si: "0.15-0.35",
      Cr: "0.70-0.90",
    },
    observacao:
      "Valores elásticos e limites em bloco (Fig. 7 EN 13906-1) referenciados em EN 10089. Confirmar Rm e dureza após têmpera/revenimento no certificado do lote; para faixa H-band, especificar 5160H (ASTM A304-11, UNS H 51600).",
  },
};

/** Obtém o material solicitado sem substituições silenciosas. */
export function obterMaterial(chave: string): MaterialMola {
  if (!Object.prototype.hasOwnProperty.call(BANCO_MATERIAIS, chave))
    throw new Error(`Material não cadastrado: ${chave}`);
  return BANCO_MATERIAIS[chave];
}

/** Valores fora da curva são apenas extensão constante, não dados do material. */
export function temperaturaForaCurva(mat: MaterialMola, tempC: number): boolean {
  if (!mat.curvaGTemp?.length) return false;
  const temperaturas = mat.curvaGTemp.map(([t]) => t);
  return tempC < Math.min(...temperaturas) || tempC > Math.max(...temperaturas);
}

export interface MaterialSugerido {
  codigo: string;
  nome: string;
  norma: string;
  tempMaxC: number;
}

export function sugerirMateriaisParaTemperatura(
  tempC: number,
  codigoAtual: string,
  banco: Record<string, MaterialMola>,
  ambiente?: "OLEO" | "VAPOR" | "LIVRE"
): MaterialSugerido[] {
  return Object.entries(banco)
    .filter(([codigo, mat]) => {
      if (codigo === codigoAtual) return false;
      const tMax = mat.tempMaxRecomendadaC ?? 80;
      const tMin = mat.tempMinRecomendadaC ?? -30;
      if (tempC > tMax || tempC < tMin) return false;
      if (ambiente === "VAPOR") {
        return codigo === "NIMONIC_90" || mat.norma.includes("10270-3");
      }
      return true;
    })
    .map(([codigo, mat]) => ({
      codigo,
      nome: mat.nome,
      norma: mat.norma,
      tempMaxC: mat.tempMaxRecomendadaC ?? 80,
    }))
    .sort((a, b) => a.tempMaxC - b.tempMaxC);
}
