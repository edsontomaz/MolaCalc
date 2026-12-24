import test from "node:test";
import assert from "node:assert/strict";
import {
  calcularCompressao,
  calcularPrato,
  calcularTorcao,
  calcularTracao,
  toleranciaDiametroAD,
  toleranciaFioEN10218_2,
} from "./engine";
import { BITOLAS_COMERCIAIS_MM, otimizarMolaCompressaoTS } from "./optimizer";

test("WEG 10013078446 (Vapor 500 °C — Nimonic 90)", () => {
  const res = calcularCompressao({
    nomeProjeto: "WEG 10013078446",
    materialChave: "NIMONIC_90",
    d: 8.0,
    D: 57.0,
    n: 9.5,
    nt: 11.5,
    L0: 166.0,
    s1: 20.0,
    s2: 52.0,
    tempC: 500.0,
    fabricacao: "enrolada_a_frio",
    extremidade: "fechada_retificada",
    regime: "estatico",
    grauDIN2095: 2,
    assentamentoNu: 0.5,
    fatorSeguranca: 1.0,
    classeTolFio: "auto",
    tauAdm: 500.0,
    forcaTransversalN: 0,
    velocidadeImpactoMs: 0,
    shotPeened: false,
    ambienteCorrosivo: false,
  });

  assert.ok(Math.abs(res.constantes.R_N_mm - 20.662) < 0.02);
  assert.ok(Math.abs(res.pontos.P2.F_N - 1074.44) < 0.5);
  assert.equal(res.flambagem.estavel, true);
  assert.equal(res.alertas.length, 0);
});

test("SRC Molas 19161144 (Classe C64 — conversão kgf -> N)", () => {
  const res = calcularCompressao({
    nomeProjeto: "SRC 19161144",
    materialChave: "EN_10270_1_SH",
    d: 3.5,
    D: 24.5,
    n: 9.5,
    nt: 11.0,
    L0: 66.0,
    s1: 7.18,
    s2: 16.75,
    tempC: 20.0,
    dMax: 3.5,
    tauAdm: 994.0,
    fabricacao: "enrolada_a_frio",
    extremidade: "fechada_retificada",
    regime: "estatico",
    grauDIN2095: 2,
    assentamentoNu: 0.5,
    fatorSeguranca: 1.0,
    classeTolFio: "auto",
    forcaTransversalN: 0,
    velocidadeImpactoMs: 0,
    shotPeened: false,
    ambienteCorrosivo: false,
  });

  assert.ok(Math.abs(res.constantes.R_N_mm - 10.94) < 0.05);
  assert.ok(Math.abs(res.pontos.P2.F_N - 183.19) < 0.5);
  assert.ok(Math.abs(res.geometria.Lc_mm - 38.5) < 0.05);
});

test("Tolerâncias EN 10218-2 e EN 15800 A_D", () => {
  assert.equal(toleranciaFioEN10218_2(0.5).classe, "T5");
  assert.equal(toleranciaFioEN10218_2(5.0).classe, "T4");
  assert.equal(toleranciaFioEN10218_2(12.0).classe, "T3");
  assert.equal(toleranciaDiametroAD(50.0, 10.0, 2), 0.8);
  assert.equal(toleranciaDiametroAD(250.0, 10.0, 2), null);
});

test("Tração, Torção e Mola Prato", () => {
  const tr = calcularTracao({
    nomeProjeto: "T",
    materialChave: "EN_10270_2_VD",
    d: 4,
    D: 32,
    n: 10,
    L0: 80,
    F0: 50,
    sTrabalho: 20,
    tempC: 80,
  });
  assert.ok(tr.F_max_N > tr.F0_N);

  const to = calcularTorcao({
    nomeProjeto: "R",
    materialChave: "EN_10270_2_VD",
    d: 3,
    D: 24,
    n: 6,
    anguloGraus: 45,
    bracoMm: 30,
    tempC: 20,
  });
  assert.ok(to.momento_Nmm > 0);

  const pr = calcularPrato({
    nomeProjeto: "P",
    materialChave: "EN_10270_2_VD",
    De: 80,
    Di: 40.5,
    t: 4,
    h0: 2.2,
    s: 1.5,
    serieEmp: 2,
    paraleloEmp: 2,
    tempC: 20,
    serieNorma: "B",
  });
  assert.ok(Math.abs(pr.F_conjunto_N - 2 * pr.F_prato_N) < 0.1);
});

test("Otimizador TS com bitola comercial", () => {
  const out = otimizarMolaCompressaoTS({
    materialChave: "NIMONIC_90",
    tempC: 500,
    F2Alvo: 1000,
    s2: 40,
    objetivo: "massa",
    fatorSeguranca: 1.2,
    usarBitolaComercial: true,
  });
  assert.ok(out !== null);
  assert.ok(BITOLAS_COMERCIAIS_MM.includes(out.d_comercial_mm));
  assert.ok(Math.abs(out.resultado.pontos.P2.F_N - 1000) < 30);
  assert.equal(out.resultado.flambagem.estavel, true);
});
