from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple


class TipoFabricacao(Enum):
    FRIO = "enrolada_a_frio"
    QUENTE = "enrolada_a_quente"


class TipoExtremidade(Enum):
    FECHADA_RETIFICADA = "fechada_retificada"
    FECHADA_NAO_RETIFICADA = "fechada_nao_retificada"
    ABERTA_NAO_RETIFICADA = "aberta_nao_retificada"


class RegimeCarga(Enum):
    ESTATICO = "estatico"
    QUASE_ESTATICO = "quase_estatico"
    DINAMICO = "dinamico"


class GrauQualidadeDIN2095(Enum):
    GRAU_1 = 1
    GRAU_2 = 2
    GRAU_3 = 3


class CondicaoAssentamento(Enum):
    ENGASTADA_LIVRE = 2.0        # nu = 2.0
    ARTICULADA_ARTICULADA = 1.0  # nu = 1.0
    ENGASTADA_GUIADA = 0.7       # nu = 0.7
    ENGASTADA_ENGASTADA = 0.5    # nu = 0.5


@dataclass
class MaterialMola:
    nome: str
    norma: str
    e_20: float                 # Módulo de elasticidade a 20 °C [MPa]
    g_20: float                 # Módulo de cisalhamento a 20 °C [MPa]
    densidade: float            # [kg/dm³]
    fator_temp_r: float = 0.0   # Coeficiente linear EN 13906-1 [1/°C]
    tau_adm_padrao: float = 0.0 # Tensão admissível de referência [MPa]
    # Curva experimental opcional G(T): lista de tuplas (T_°C, G_MPa)
    curva_g_temp: List[Tuple[float, float]] = field(default_factory=list)

    def shear_modulus(self, temp_c: float) -> float:
        """Retorna G(T) em MPa por interpolação linear ou fórmula da EN 13906-1."""
        if self.curva_g_temp:
            pontos = sorted(self.curva_g_temp, key=lambda p: p[0])
            if temp_c <= pontos[0][0]:
                return pontos[0][1]
            if temp_c >= pontos[-1][0]:
                return pontos[-1][1]
            for (t0, g0), (t1, g1) in zip(pontos, pontos[1:]):
                if t0 <= temp_c <= t1:
                    return g0 + (g1 - g0) * (temp_c - t0) / (t1 - t0)
        return self.g_20 * (1.0 - self.fator_temp_r * (temp_c - 20.0))


# Banco de materiais baseado nos documentos do caderno (EN 13906-1 / WEG / TGM)
BANCO_MATERIAIS: Dict[str, MaterialMola] = {
    "EN_10270_1_SH": MaterialMola(
        nome="Aço Mola EN 10270-1 (SH/DH)",
        norma="EN 10270-1",
        e_20=206_000.0,
        g_20=81_500.0,
        densidade=7.85,
        fator_temp_r=0.25e-3,
        tau_adm_padrao=885.87,
    ),
    "EN_10270_2_VD": MaterialMola(
        nome="Aço Mola Temperado em Óleo EN 10270-2",
        norma="EN 10270-2",
        e_20=206_000.0,
        g_20=79_500.0,
        densidade=7.85,
        fator_temp_r=0.25e-3,
        tau_adm_padrao=800.0,
    ),
    "EN_10270_3_14462": MaterialMola(
        nome="Inox Duplex X2CrNiMoN22-5-3 (1.4462, cond. HT)",
        norma="EN 10270-3",
        e_20=205_000.0,
        g_20=79_000.0,
        densidade=7.85,
        fator_temp_r=0.40e-3,
        tau_adm_padrao=700.0,
    ),
    "EN_10270_3_14568": MaterialMola(
        nome="Inox X7CrNiAl17-7 (1.4568, cond. HT)",
        norma="EN 10270-3",
        e_20=200_000.0,
        g_20=78_000.0,
        densidade=7.85,
        fator_temp_r=0.40e-3,
        tau_adm_padrao=720.0,
    ),
    "NIMONIC_90": MaterialMola(
        nome="Nimonic 90 (Vapor / Alta Temperatura)",
        norma="WEG 10013078446 / DIN 2089",
        e_20=210_000.0,
        g_20=82_500.0,
        densidade=8.18,
        tau_adm_padrao=500.0,
        curva_g_temp=[
            (20.0, 82_500.0),
            (300.0, 75_500.0),
            (500.0, 71_000.0),
        ],
    ),
}


@dataclass
class MolaCompressaoInput:
    nome_projeto: str
    material: MaterialMola
    d: float                           # Diâmetro do fio [mm]
    D: float                           # Diâmetro médio [mm]
    n: float                           # Número de espiras ativas [-]
    L0: float                          # Comprimento livre [mm]
    temp_c: float = 20.0               # Temperatura de operação [°C]
    s1: float = 0.0                    # Deflexão no ponto 1 [mm]
    s2: float = 0.0                    # Deflexão no ponto 2 [mm]
    nt: Optional[float] = None         # Espiras totais (opcional)
    d_max: Optional[float] = None      # Limite superior de d [mm]
    tau_adm: Optional[float] = None    # Override de tensão admissível [MPa]
    fabricacao: TipoFabricacao = TipoFabricacao.FRIO
    extremidade: TipoExtremidade = TipoExtremidade.FECHADA_RETIFICADA
    regime: RegimeCarga = RegimeCarga.ESTATICO
    grau_din2095: GrauQualidadeDIN2095 = GrauQualidadeDIN2095.GRAU_2
    assentamento: CondicaoAssentamento = CondicaoAssentamento.ENGASTADA_ENGASTADA
    velocidade_impacto: float = 0.0    # [m/s]


class CalculadoraMolaCompressao:
    """Motor de cálculo de molas cilíndricas de compressão (EN 13906-1 / DIN 2095)."""

    FATOR_Q_DIN2095 = {
        GrauQualidadeDIN2095.GRAU_1: 0.63,
        GrauQualidadeDIN2095.GRAU_2: 1.00,
        GrauQualidadeDIN2095.GRAU_3: 1.60,
    }

    def __init__(self, dados: MolaCompressaoInput) -> None:
        self.inp = dados

    @staticmethod
    def fator_bergstrasser(w: float) -> float:
        return (w + 0.5) / (w - 0.75)

    @staticmethod
    def fator_wahl(w: float) -> float:
        return ((4.0 * w - 1.0) / (4.0 * w - 4.0)) + (0.615 / w)

    def espiras_totais(self) -> float:
        if self.inp.nt is not None:
            return self.inp.nt
        acrescimo = 2.0 if self.inp.fabricacao == TipoFabricacao.FRIO else 1.5
        return self.inp.n + acrescimo

    def comprimento_solido(self) -> float:
        nt = self.espiras_totais()
        d_max = self.inp.d_max if self.inp.d_max is not None else self.inp.d
        if self.inp.fabricacao == TipoFabricacao.FRIO:
            if self.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA:
                return nt * d_max
            return (nt + 1.5) * d_max
        else:
            if self.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA:
                return (nt - 0.3) * d_max
            return (nt + 1.1) * d_max

    def folga_minima_sa(self) -> float:
        n, D, d = self.inp.n, self.inp.D, self.inp.d
        if self.inp.fabricacao == TipoFabricacao.FRIO:
            sa = n * (0.0015 * (D ** 2) / d + 0.1 * d)
            if self.inp.regime == RegimeCarga.DINAMICO:
                sa *= 1.5
            return sa
        else:
            sa = 0.02 * n * (D + d)
            if self.inp.regime == RegimeCarga.DINAMICO:
                sa *= 2.0
            return sa

    def aumento_diametro_externo(self, sc: float) -> float:
        n, D, d = self.inp.n, self.inp.D, self.inp.d
        if self.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA:
            m = (sc + n * d) / n
        else:
            m = (sc + (n + 1.5) * d) / n
        return 0.1 * (m ** 2 - 0.8 * m * d - 0.2 * d ** 2) / D

    def deflexao_flambagem(self, G: float, E: float) -> Optional[float]:
        """Retorna s_K [mm], ou None se a mola for incondicionalmente estável."""
        nu = self.inp.assentamento.value
        rel = G / E
        termo_interno = ((1.0 - rel) / (0.5 + rel)) * ((math.pi * self.inp.D) / (nu * self.inp.L0)) ** 2
        radicando = 1.0 - termo_interno
        if radicando < 0.0:
            return None
        return self.inp.L0 * (0.5 / (1.0 - rel)) * (1.0 - math.sqrt(radicando))

    def tolerancias_din2095(self) -> Dict[str, float]:
        De = self.inp.D + self.inp.d
        L0 = self.inp.L0
        Q = self.FATOR_Q_DIN2095[self.inp.grau_din2095]
        if self.inp.grau_din2095 == GrauQualidadeDIN2095.GRAU_1:
            e1, e2 = 0.03 * L0, 0.015 * De
        elif self.inp.grau_din2095 == GrauQualidadeDIN2095.GRAU_2:
            e1, e2 = 0.05 * L0, 0.03 * De
        else:
            e1, e2 = 0.08 * L0, 0.06 * De
        return {"Q": Q, "e1_max_mm": e1, "e2_max_mm": e2}

    def calcular(self) -> Dict[str, object]:
        inp = self.inp
        d, D, n, L0 = inp.d, inp.D, inp.n, inp.L0
        De = D + d
        Di = D - d
        w = D / d
        nt = self.espiras_totais()

        G = inp.material.shear_modulus(inp.temp_c)
        # Mantém E proporcional à queda de G se houver curva experimental
        E = inp.material.e_20 * (G / inp.material.g_20)

        k_berg = self.fator_bergstrasser(w)
        k_wahl = self.fator_wahl(w)

        R = (G * (d ** 4)) / (8.0 * (D ** 3) * n)
        Lc = self.comprimento_solido()
        Sa = self.folga_minima_sa()
        Ln = Lc + Sa
        sc = L0 - Lc
        sn = L0 - Ln
        delta_De = self.aumento_diametro_externo(sc)

        def ponto(s: float) -> Dict[str, float]:
            F = R * s
            tau = (8.0 * D * F) / (math.pi * (d ** 3))
            return {
                "s_mm": round(s, 3),
                "L_mm": round(L0 - s, 3),
                "F_N": round(F, 2),
                "tau_MPa": round(tau, 2),
                "tau_k_MPa": round(k_berg * tau, 2),
                "W_Nmm": round(0.5 * F * s, 2),
            }

        p1 = ponto(inp.s1)
        p2 = ponto(inp.s2)
        pn = ponto(sn)
        pbl = ponto(sc)

        sK = self.deflexao_flambagem(G, E)
        fator_flambagem = (sK / inp.s2) if (sK is not None and inp.s2 > 0) else None
        estavel_flambagem = True if sK is None else (inp.s2 < sK)

        tau_st = inp.velocidade_impacto * math.sqrt(2e-3 * inp.material.densidade * G)
        tau_adm = inp.tau_adm if inp.tau_adm is not None else inp.material.tau_adm_padrao
        tol = self.tolerancias_din2095()

        alertas: List[str] = []
        if not (4.0 <= w <= 20.0):
            alertas.append(f"Índice w={w:.2f} fora da faixa recomendada DIN 2095 (4 a 20).")
        if n < 2.0:
            alertas.append(f"Número de espiras ativas n={n} abaixo do mínimo DIN 2095 (n >= 2).")
        if p2["tau_MPa"] > tau_adm:
            alertas.append(f"Tensão nominal em L2 ({p2['tau_MPa']} MPa) excede tau_adm ({tau_adm} MPa).")
        if inp.s2 > sn:
            alertas.append(f"Curso em L2 (s2={inp.s2:.2f} mm) ultrapassa o limite seguro sn={sn:.2f} mm.")
        if not estavel_flambagem:
            alertas.append(f"Risco de flambagem: s2={inp.s2:.2f} mm >= sK={sK:.2f} mm.")

        return {
            "projeto": inp.nome_projeto,
            "material": inp.material.nome,
            "temperatura_C": inp.temp_c,
            "geometria": {
                "d_mm": d, "D_mm": D, "De_mm": De, "Di_mm": Di,
                "n": n, "nt": nt, "w": round(w, 3),
                "L0_mm": L0, "Lc_mm": round(Lc, 2), "Sa_mm": round(Sa, 2), "Ln_mm": round(Ln, 2),
                "delta_De_mm": round(delta_De, 3),
            },
            "constantes": {
                "G_MPa": round(G, 1),
                "E_MPa": round(E, 1),
                "R_N_mm": round(R, 3),
                "k_bergstrasser": round(k_berg, 4),
                "k_wahl": round(k_wahl, 4),
            },
            "pontos": {"P1": p1, "P2": p2, "Pn": pn, "Pbl": pbl},
            "flambagem": {
                "sK_mm": round(sK, 2) if sK is not None else "Incondicionalmente estável",
                "fator_seguranca": round(fator_flambagem, 2) if fator_flambagem is not None else "N/A",
                "estavel": estavel_flambagem,
            },
            "impacto_tau_St_MPa": round(tau_st, 2),
            "tolerancias_DIN2095": tol,
            "tau_adm_MPa": tau_adm,
            "alertas": alertas,
        }


def imprimir_relatorio(res: Dict[str, object]) -> None:
    print("=" * 72)
    print(f"PROJETO: {res['projeto']} | MATERIAL: {res['material']} | T = {res['temperatura_C']} °C")
    print("=" * 72)
    g = res["geometria"]
    c = res["constantes"]
    print(f"d = {g['d_mm']} mm | Dm = {g['D_mm']} mm | De = {g['De_mm']} mm | Di = {g['Di_mm']} mm | w = {g['w']}")
    print(f"n = {g['n']} | nt = {g['nt']} | L0 = {g['L0_mm']} mm | Lc = {g['Lc_mm']} mm | Sa = {g['Sa_mm']} mm | Ln = {g['Ln_mm']} mm")
    print(f"G(T) = {c['G_MPa']} MPa | R = {c['R_N_mm']} N/mm | k(Berg.) = {c['k_bergstrasser']} | k(Wahl) = {c['k_wahl']}")
    print("-" * 72)
    print(f"{'Ponto':<6} {'s [mm]':>8} {'L [mm]':>8} {'F [N]':>10} {'tau [MPa]':>11} {'tau_k [MPa]':>12}")
    for nome, p in res["pontos"].items():
        print(f"{nome:<6} {p['s_mm']:>8.2f} {p['L_mm']:>8.2f} {p['F_N']:>10.2f} {p['tau_MPa']:>11.2f} {p['tau_k_MPa']:>12.2f}")
    tol = res["tolerancias_DIN2095"]
    fl = res["flambagem"]
    print("-" * 72)
    print(f"Flambagem: sK = {fl['sK_mm']} | Estável = {fl['estavel']} | ΔDe(bloco) = {g['delta_De_mm']} mm")
    print(f"DIN 2095: Q = {tol['Q']} | e1 max = {tol['e1_max_mm']:.2f} mm | e2 max = {tol['e2_max_mm']:.2f} mm")
    if res["alertas"]:
        print("ALERTAS:")
        for a in res["alertas"]:
            print(f"  [!] {a}")
    else:
        print("STATUS: Aprovada em todos os critérios verificados.")
    print()


if __name__ == "__main__":
    # Preset 1: Vapor — WEG 10013078446 (comparando 20 °C, 300 °C e 500 °C)
    for temp in (20.0, 300.0, 500.0):
        weg_vapor = MolaCompressaoInput(
            nome_projeto=f"WEG 10013078446 (Vapor {int(temp)} °C)",
            material=BANCO_MATERIAIS["NIMONIC_90"],
            d=8.0, D=57.0, n=9.5, nt=11.5, L0=166.0,
            s1=20.0, s2=52.0, temp_c=temp,
            fabricacao=TipoFabricacao.FRIO,
            extremidade=TipoExtremidade.FECHADA_RETIFICADA,
            tau_adm=500.0,
        )
        imprimir_relatorio(CalculadoraMolaCompressao(weg_vapor).calcular())

    # Preset 2: Óleo — TGM BR010101 (EN 10270-SH, 25–80 °C)
    tgm_oleo = MolaCompressaoInput(
        nome_projeto="TGM BR010101 (Óleo 80 °C)",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],
        d=6.0, D=69.5, n=3.0, nt=5.0, L0=110.0,
        s1=15.0, s2=50.0, temp_c=80.0,
        fabricacao=TipoFabricacao.FRIO,
        extremidade=TipoExtremidade.FECHADA_RETIFICADA,
        grau_din2095=GrauQualidadeDIN2095.GRAU_2,
        tau_adm=885.87,
    )
    imprimir_relatorio(CalculadoraMolaCompressao(tgm_oleo).calcular())
