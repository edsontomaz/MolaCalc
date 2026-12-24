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


class ClasseArameEN10270_2(Enum):
    FD = "estatica (0,50–17,00 mm)"
    TD = "fadiga media (0,50–10,00 mm)"
    VD = "alta fadiga (0,50–10,00 mm)"


class SerieMolaPrato(Enum):
    SERIE_A = "Série A (mais rígida / curva mais próxima da linear)"
    SERIE_B = "Série B (intermediária)"
    SERIE_C = "Série C (mais flexível / tendência regressiva)"


class ClasseToleranciaFio(Enum):
    AUTO = "auto"   # EN 10270-2 §6.8.1 (T5 <= 0,80 | T4 <= 10,00 | T3 > 10,00)
    T3 = "T3"       # ±0,021 · d
    T4 = "T4"       # ±0,015 · d
    T5 = "T5"       # ±0,010 · d


def tolerancia_fio_en10218_2(
    d_mm: float,
    classe: ClasseToleranciaFio = ClasseToleranciaFio.AUTO,
) -> Dict[str, object]:
    """
    Calcula d_min, d_max e ovalização máxima pelos fatores da EN 10218-2:2012.
    No modo AUTO, seleciona a classe conforme EN 10270-2:2011 §6.8.1.
    """
    if classe == ClasseToleranciaFio.AUTO:
        if d_mm <= 0.80:
            classe_eff = ClasseToleranciaFio.T5
        elif d_mm <= 10.00:
            classe_eff = ClasseToleranciaFio.T4
        else:
            classe_eff = ClasseToleranciaFio.T3
    else:
        classe_eff = classe

    fatores = {
        ClasseToleranciaFio.T3: 0.021,
        ClasseToleranciaFio.T4: 0.015,
        ClasseToleranciaFio.T5: 0.010,
    }
    tol_mais_menos = fatores[classe_eff] * d_mm
    tol_total = 2.0 * tol_mais_menos

    return {
        "classe": classe_eff.value,
        "tol_mm": round(tol_mais_menos, 4),
        "d_min_mm": round(d_mm - tol_mais_menos, 4),
        "d_max_mm": round(d_mm + tol_mais_menos, 4),
        "ovalizacao_max_mm": round(0.5 * tol_total, 4),
    }


@dataclass
class MaterialMola:
    nome: str
    norma: str
    e_20: float                 # Módulo de elasticidade a 20 °C [MPa]
    g_20: float                 # Módulo de cisalhamento a 20 °C [MPa]
    densidade: float            # [kg/dm³]
    fator_temp_r: float = 0.0   # Coeficiente linear EN 13906-1 [1/°C]
    tau_adm_padrao: float = 0.0 # Tensão de cisalhamento admissível [MPa]
    sigma_adm_padrao: float = 0.0  # Tensão normal (flexão) admissível [MPa]
    poisson: float = 0.30
    rm_min_mpa: Optional[float] = None  # Resistência mínima à tração Rm [MPa]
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

    def young_modulus(self, temp_c: float) -> float:
        """Retorna E(T) em MPa proporcional à variação de G(T)."""
        g_t = self.shear_modulus(temp_c)
        return self.e_20 * (g_t / self.g_20)


BANCO_MATERIAIS: Dict[str, MaterialMola] = {
    "EN_10270_1_SH": MaterialMola(
        nome="Aço Mola EN 10270-1 (SH/DH)",
        norma="EN 10270-1",
        e_20=206_000.0, g_20=81_500.0, densidade=7.85,
        fator_temp_r=0.25e-3, tau_adm_padrao=885.87, sigma_adm_padrao=1250.0,
    ),
    "EN_10270_2_VD": MaterialMola(
        nome="Aço Mola Temperado em Óleo EN 10270-2",
        norma="EN 10270-2",
        e_20=206_000.0, g_20=79_500.0, densidade=7.85,
        fator_temp_r=0.25e-3, tau_adm_padrao=800.0, sigma_adm_padrao=1150.0,
    ),
    "EN_10270_3_14462": MaterialMola(
        nome="Inox Duplex X2CrNiMoN22-5-3 (1.4462, cond. HT)",
        norma="EN 10270-3",
        e_20=205_000.0, g_20=79_000.0, densidade=7.85,
        fator_temp_r=0.40e-3, tau_adm_padrao=700.0, sigma_adm_padrao=1000.0,
    ),
    "EN_10270_3_14568": MaterialMola(
        nome="Inox X7CrNiAl17-7 (1.4568, cond. HT)",
        norma="EN 10270-3",
        e_20=200_000.0, g_20=78_000.0, densidade=7.85,
        fator_temp_r=0.40e-3, tau_adm_padrao=720.0, sigma_adm_padrao=1050.0,
    ),
    "NIMONIC_90": MaterialMola(
        nome="Nimonic 90 (Vapor / Alta Temperatura)",
        norma="Curva de referência / DIN 2089",
        e_20=210_000.0, g_20=82_500.0, densidade=8.18,
        tau_adm_padrao=500.0, sigma_adm_padrao=780.0,
        curva_g_temp=[
            (20.0, 82_500.0),
            (300.0, 75_500.0),
            (500.0, 71_000.0),
        ],
    ),
    "EN_10089": MaterialMola(
        nome="Aço Mola Enrolado a Quente EN 10089",
        norma="EN 13906-1 / EN 10089",
        e_20=206_000.0, g_20=78_500.0, densidade=7.85,
        fator_temp_r=0.25e-3, tau_adm_padrao=750.0, sigma_adm_padrao=1100.0,
    ),
    "EN_10270_3_14310": MaterialMola(
        nome="Inox X10CrNi18-8 (1.4310, cond. HT)",
        norma="EN 10270-3",
        e_20=185_000.0, g_20=73_000.0, densidade=7.85,
        fator_temp_r=0.40e-3, tau_adm_padrao=680.0, sigma_adm_padrao=980.0,
    ),
    "EN_10270_3_14401": MaterialMola(
        nome="Inox X5CrNiMo17-12-2 (1.4401, cond. HT)",
        norma="EN 10270-3",
        e_20=180_000.0, g_20=71_000.0, densidade=7.85,
        fator_temp_r=0.40e-3, tau_adm_padrao=650.0, sigma_adm_padrao=950.0,
    ),
    "EN_10270_3_14539": MaterialMola(
        nome="Inox X1NiCrMoCu25-20-5 (1.4539, cond. HT)",
        norma="EN 10270-3",
        e_20=185_000.0, g_20=71_000.0, densidade=7.85,
        fator_temp_r=0.40e-3, tau_adm_padrao=620.0, sigma_adm_padrao=900.0,
    ),
    "EN_12166_CUSN6": MaterialMola(
        nome="Bronze Fosforoso CuSn6 R950",
        norma="EN 12166",
        e_20=115_000.0, g_20=42_000.0, densidade=8.73,
        fator_temp_r=0.40e-3, tau_adm_padrao=400.0, sigma_adm_padrao=600.0,
    ),
    "EN_12166_CUBE2": MaterialMola(
        nome="Cobre-Berílio CuBe2",
        norma="EN 12166",
        e_20=120_000.0, g_20=47_000.0, densidade=8.80,
        fator_temp_r=0.40e-3, tau_adm_padrao=520.0, sigma_adm_padrao=780.0,
    ),
}


# ---------------------------------------------------------------------------
# 1. MOLA DE COMPRESSÃO (EN 13906-1)
# ---------------------------------------------------------------------------
@dataclass
class MolaCompressaoInput:
    nome_projeto: str
    material: MaterialMola
    d: float
    D: float
    n: float
    L0: float
    temp_c: float = 20.0
    s1: float = 0.0
    s2: float = 0.0
    nt: Optional[float] = None
    d_max: Optional[float] = None
    tau_adm: Optional[float] = None
    fabricacao: TipoFabricacao = TipoFabricacao.FRIO
    extremidade: TipoExtremidade = TipoExtremidade.FECHADA_RETIFICADA
    regime: RegimeCarga = RegimeCarga.ESTATICO
    grau_din2095: GrauQualidadeDIN2095 = GrauQualidadeDIN2095.GRAU_2
    assentamento: CondicaoAssentamento = CondicaoAssentamento.ENGASTADA_ENGASTADA
    velocidade_impacto: float = 0.0
    fator_seguranca: float = 1.0       # Ex.: 1.25 = 25% de margem sobre tau_adm
    classe_tol_fio: ClasseToleranciaFio = ClasseToleranciaFio.AUTO
    rm_mpa: Optional[float] = None      # Override de Rm mínimo [MPa]


class CalculadoraMolaCompressao:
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

    def massa_kg(self) -> float:
        """Massa aproximada da mola [kg] a partir do comprimento desenvolvido do fio."""
        nt = self.espiras_totais()
        area_mm2 = (math.pi / 4.0) * (self.inp.d ** 2)
        comp_mm = math.pi * self.inp.D * nt
        volume_dm3 = (area_mm2 * comp_mm) / 1e6
        return volume_dm3 * self.inp.material.densidade

    def info_tolerancia_fio(self) -> Dict[str, object]:
        tol_fio = tolerancia_fio_en10218_2(self.inp.d, self.inp.classe_tol_fio)
        if self.inp.d_max is not None:
            tol_fio["d_max_mm"] = round(self.inp.d_max, 4)
            tol_fio["origem_d_max"] = "manual"
        else:
            tol_fio["origem_d_max"] = f"EN 10218-2 ({tol_fio['classe']})"
        return tol_fio

    def comprimento_solido(self) -> float:
        nt = self.espiras_totais()
        d_max = float(self.info_tolerancia_fio()["d_max_mm"])
        if self.inp.fabricacao == TipoFabricacao.FRIO:
            if self.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA:
                return nt * d_max
            return (nt + 1.5) * d_max
        if self.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA:
            return (nt - 0.3) * d_max
        return (nt + 1.1) * d_max

    def folga_minima_sa(self) -> float:
        n, D, d = self.inp.n, self.inp.D, self.inp.d
        if self.inp.fabricacao == TipoFabricacao.FRIO:
            sa = n * (0.0015 * (D ** 2) / d + 0.1 * d)
            return sa * 1.5 if self.inp.regime == RegimeCarga.DINAMICO else sa
        sa = 0.02 * n * (D + d)
        return sa * 2.0 if self.inp.regime == RegimeCarga.DINAMICO else sa

    def aumento_diametro_externo(self, sc: float) -> float:
        n, D, d = self.inp.n, self.inp.D, self.inp.d
        if self.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA:
            m = (sc + n * d) / n
        else:
            m = (sc + (n + 1.5) * d) / n
        return 0.1 * (m ** 2 - 0.8 * m * d - 0.2 * d ** 2) / D

    def deflexao_flambagem(self, G: float, E: float) -> Optional[float]:
        nu = self.inp.assentamento.value
        rel = G / E
        termo = ((1.0 - rel) / (0.5 + rel)) * ((math.pi * self.inp.D) / (nu * self.inp.L0)) ** 2
        if 1.0 - termo < 0.0:
            return None
        return self.inp.L0 * (0.5 / (1.0 - rel)) * (1.0 - math.sqrt(1.0 - termo))

    def tolerancias_din2095(
        self,
        R: float,
        F1: float = 0.0,
        F2: float = 0.0,
        Fn: float = 0.0,
    ) -> Dict[str, float]:
        """
        Tolerâncias DIN 2095 / EN 15800 (Anexo A) para 4 <= w <= 20:
        - k_f e a_F conforme Eqs. (A.1) e (A.2)
        - A_F = ±(a_F * k_f + 1,5 * F / 100) * Q
        - A_L0 = ±(a_F * k_f * Q) / R
        """
        d, D, n, L0 = self.inp.d, self.inp.D, self.inp.n, self.inp.L0
        De = D + d
        w = D / d
        Q = self.FATOR_Q_DIN2095[self.inp.grau_din2095]

        if self.inp.grau_din2095 == GrauQualidadeDIN2095.GRAU_1:
            e1, e2 = 0.03 * L0, 0.015 * De
        elif self.inp.grau_din2095 == GrauQualidadeDIN2095.GRAU_2:
            e1, e2 = 0.05 * L0, 0.03 * De
        else:
            e1, e2 = 0.08 * L0, 0.06 * De

        kf = -1.0 / (3.0 * n ** 2) + 8.0 / (5.0 * n) + 0.803
        w10 = w / 10.0
        aF = 65.92 * (d ** 3.3 / D ** 1.6) * (
            -0.84 * w10 ** 3 + 3.781 * w10 ** 2 - 4.244 * w10 + 2.274
        )
        # Garante aF não negativo caso w saia da faixa 4..20
        aF = max(aF, 0.0)

        a_L0 = (aF * kf * Q) / R if R > 0 else 0.0
        a_F1 = (aF * kf + 1.5 * F1 / 100.0) * Q if F1 > 0 else 0.0
        a_F2 = (aF * kf + 1.5 * F2 / 100.0) * Q if F2 > 0 else 0.0
        a_Fn = (aF * kf + 1.5 * Fn / 100.0) * Q if Fn > 0 else 0.0

        return {
            "Q": Q,
            "k_f": round(kf, 4),
            "a_F": round(aF, 4),
            "A_L0_mm": round(a_L0, 3),
            "A_F1_N": round(a_F1, 2),
            "A_F2_N": round(a_F2, 2),
            "A_Fn_N": round(a_Fn, 2),
            "e1_max_mm": round(e1, 3),
            "e2_max_mm": round(e2, 3),
        }

    def frequencia_natural_hz(self, G: float) -> float:
        """Frequência natural de 1ª ordem [Hz] — EN 13906-1:2013 Eq. (20)."""
        d, D, n = self.inp.d, self.inp.D, self.inp.n
        rho = self.inp.material.densidade
        return (3560.0 * d / (n * D ** 2)) * math.sqrt(G / rho)

    def estimar_relaxacao_48h_pct(self, tau_mpa: float, temp_c: Optional[float] = None) -> Dict[str, object]:
        """
        Estimativa interpolada da perda de força por relaxação após 48 h [%]
        baseada nas curvas de referência da EN 13906-1 Anexo A (ex.: Fig. A.2,
        EN 10270-2 VDC/FDC não jateado). Valores fora de 20–80 °C ou 1–6 mm
        são aproximações indicativas e devem ser confirmados com o fornecedor.
        """
        T = self.inp.temp_c if temp_c is None else temp_c
        d = self.inp.d

        base = {
            (1.0, 20.0): [(400, 0.5), (600, 1.4), (750, 2.6), (850, 4.0)],
            (1.0, 40.0): [(400, 1.1), (600, 2.7), (750, 5.2), (850, 8.0)],
            (1.0, 80.0): [(400, 1.8), (600, 4.3), (750, 8.0), (850, 12.0)],
            (6.0, 20.0): [(350, 0.5), (500, 1.2), (650, 2.5), (750, 4.0)],
            (6.0, 40.0): [(350, 1.6), (500, 3.0), (650, 5.3), (750, 8.0)],
            (6.0, 80.0): [(350, 2.9), (500, 5.2), (650, 8.6), (750, 12.0)],
        }

        def interp_curva(pts, x):
            if x <= pts[0][0]:
                return max(0.0, pts[0][1] * (x / pts[0][0]))
            if x >= pts[-1][0]:
                x0, y0 = pts[-2]
                x1, y1 = pts[-1]
                return max(0.0, y1 + (y1 - y0) / (x1 - x0) * (x - x1))
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                if x0 <= x <= x1:
                    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            return 0.0

        def para_d_e_t(d_ref: float, t_val: float) -> float:
            t_clamp = max(20.0, min(80.0, t_val))
            if t_clamp <= 40.0:
                f = (t_clamp - 20.0) / 20.0
                return (1 - f) * interp_curva(base[(d_ref, 20.0)], tau_mpa) + f * interp_curva(base[(d_ref, 40.0)], tau_mpa)
            f = (t_clamp - 40.0) / 40.0
            return (1 - f) * interp_curva(base[(d_ref, 40.0)], tau_mpa) + f * interp_curva(base[(d_ref, 80.0)], tau_mpa)

        d_clamp = max(1.0, min(6.0, d))
        fd = (d_clamp - 1.0) / 5.0
        pct = (1 - fd) * para_d_e_t(1.0, T) + fd * para_d_e_t(6.0, T)

        fora_faixa = (T > 80.0) or (d > 6.0) or (d < 1.0)
        return {
            "relaxacao_48h_pct": round(pct, 2),
            "tau_MPa": round(tau_mpa, 2),
            "temperatura_C": round(T, 1),
            "estimativa_fora_faixa": fora_faixa,
        }

    def envelope_goodman(self, tau_k1: float, tau_k2: float) -> Dict[str, object]:
        """
        Envelope simplificado de fadiga infinita (Goodman, N = 10^7 ciclos)
        baseado nas curvas típicas da EN 13906-1:2013 Figs. 17–22.
        """
        d = self.inp.d
        if d <= 2.0:
            tau_kO_0, tau_kO_max = 520.0, 900.0
        elif d <= 5.0:
            tau_kO_0, tau_kO_max = 460.0, 820.0
        elif d <= 8.0:
            tau_kO_0, tau_kO_max = 410.0, 740.0
        else:
            tau_kO_0, tau_kO_max = 370.0, 680.0

        tau_kU_max = tau_kO_max
        tau_kU_joelho = (tau_kO_max - tau_kO_0) / 0.85

        tau_kU = min(tau_k1, tau_k2)
        tau_kO = max(tau_k1, tau_k2)
        tau_kh = tau_kO - tau_kU

        if tau_kU <= tau_kU_joelho:
            limite_sup = tau_kO_0 + 0.85 * tau_kU
        else:
            limite_sup = tau_kO_max

        aprovado_fadiga = (tau_kU >= 0.0) and (tau_kO <= limite_sup) and (tau_kU <= tau_kU_max)
        return {
            "tau_kU_MPa": round(tau_kU, 2),
            "tau_kO_MPa": round(tau_kO, 2),
            "tau_kh_MPa": round(tau_kh, 2),
            "limite_tau_kO_MPa": round(limite_sup, 2),
            "tau_kO_0_MPa": tau_kO_0,
            "tau_kO_max_MPa": tau_kO_max,
            "tau_kU_joelho_MPa": round(tau_kU_joelho, 2),
            "aprovado_vida_infinita": aprovado_fadiga,
        }

    def calcular(self) -> Dict[str, object]:
        inp = self.inp
        d, D, n, L0 = inp.d, inp.D, inp.n, inp.L0
        De, Di, w = D + d, D - d, D / d
        nt = self.espiras_totais()

        G = inp.material.shear_modulus(inp.temp_c)
        E = inp.material.young_modulus(inp.temp_c)
        k_berg = self.fator_bergstrasser(w)
        k_wahl = self.fator_wahl(w)

        R = (G * (d ** 4)) / (8.0 * (D ** 3) * n)
        Lc = self.comprimento_solido()
        Sa = self.folga_minima_sa()
        Ln = Lc + Sa
        sc = L0 - Lc
        sn = L0 - Ln
        delta_De = self.aumento_diametro_externo(sc)
        massa = self.massa_kg()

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

        p1, p2, pn, pbl = ponto(inp.s1), ponto(inp.s2), ponto(sn), ponto(sc)
        sK = self.deflexao_flambagem(G, E)
        estavel = True if sK is None else (inp.s2 < sK)
        tau_st = inp.velocidade_impacto * math.sqrt(2e-3 * inp.material.densidade * G)
        tol_fio = self.info_tolerancia_fio()
        rm_val = inp.rm_mpa if inp.rm_mpa is not None else inp.material.rm_min_mpa
        tau_c_zul = (0.56 * rm_val) if rm_val is not None else None

        if inp.tau_adm is not None:
            tau_adm_base = inp.tau_adm
        elif tau_c_zul is not None:
            tau_adm_base = tau_c_zul
        else:
            tau_adm_base = inp.material.tau_adm_padrao
        fs = max(inp.fator_seguranca, 1.0)
        tau_adm_efetivo = tau_adm_base / fs
        fs_real = (tau_adm_base / p2["tau_MPa"]) if p2["tau_MPa"] > 0 else float("inf")
        fe_hz = self.frequencia_natural_hz(G)
        tol = self.tolerancias_din2095(R, F1=p1["F_N"], F2=p2["F_N"], Fn=pn["F_N"])
        relax = self.estimar_relaxacao_48h_pct(p2["tau_MPa"], inp.temp_c)
        goodman = self.envelope_goodman(p1["tau_k_MPa"], p2["tau_k_MPa"])

        alertas: List[str] = []
        if not (4.0 <= w <= 20.0):
            alertas.append(f"Índice w={w:.2f} fora da faixa recomendada DIN 2095 (4 a 20).")
        if n < 2.0:
            alertas.append(f"Espiras ativas n={n} abaixo do mínimo DIN 2095 (n >= 2).")
        if p2["tau_MPa"] > tau_adm_efetivo:
            alertas.append(
                f"Tensão em L2 ({p2['tau_MPa']} MPa) excede o limite com margem "
                f"({tau_adm_efetivo:.1f} MPa para FS = {fs:.2f})."
            )
        if inp.s2 > sn:
            alertas.append(f"Curso s2={inp.s2:.2f} mm ultrapassa o limite seguro sn={sn:.2f} mm.")
        if not estavel:
            alertas.append(f"Risco de flambagem: s2={inp.s2:.2f} mm >= sK={sK:.2f} mm.")

        return {
            "tipo": "Compressão",
            "projeto": inp.nome_projeto,
            "material": inp.material.nome,
            "temperatura_C": inp.temp_c,
            "massa_kg": round(massa, 4),
            "geometria": {
                "d_mm": d, "D_mm": D, "De_mm": De, "Di_mm": Di,
                "n": n, "nt": nt, "w": round(w, 3),
                "L0_mm": L0, "Lc_mm": round(Lc, 2), "Sa_mm": round(Sa, 2),
                "Ln_mm": round(Ln, 2), "sc_mm": round(sc, 2), "sn_mm": round(sn, 2),
                "delta_De_mm": round(delta_De, 3),
            },
            "constantes": {
                "G_MPa": round(G, 1), "E_MPa": round(E, 1),
                "R_N_mm": round(R, 3), "k_bergstrasser": round(k_berg, 4),
                "k_wahl": round(k_wahl, 4),
            },
            "pontos": {"P1": p1, "P2": p2, "Pn": pn, "Pbl": pbl},
            "flambagem": {
                "nu": inp.assentamento.value,
                "lambda_nu": round(inp.assentamento.value * L0 / D, 3),
                "s2_sobre_L0": round(inp.s2 / L0, 4),
                "sK_mm": round(sK, 2) if sK is not None else None,
                "estavel": estavel,
            },
            "impacto_tau_St_MPa": round(tau_st, 2),
            "frequencia_natural_Hz": round(fe_hz, 2),
            "relaxacao_48h": relax,
            "goodman": goodman,
            "tolerancias_DIN2095": tol,
            "tolerancia_fio_EN10218_2": tol_fio,
            "rm_MPa": round(rm_val, 1) if rm_val is not None else None,
            "tau_c_zul_MPa": round(tau_c_zul, 2) if tau_c_zul is not None else None,
            "tau_adm_MPa": round(tau_adm_base, 2),
            "fator_seguranca_alvo": round(fs, 2),
            "tau_adm_efetivo_MPa": round(tau_adm_efetivo, 2),
            "fator_seguranca_real": round(fs_real, 2) if fs_real != float("inf") else None,
            "alertas": alertas,
        }


# ---------------------------------------------------------------------------
# 2. MOLA DE TRAÇÃO (EN 13906-2)
# ---------------------------------------------------------------------------
@dataclass
class MolaTracaoInput:
    nome_projeto: str
    material: MaterialMola
    d: float
    D: float
    n: float
    L0: float                  # Comprimento livre interno entre ganchos [mm]
    F0: float = 0.0            # Força de pré-tensão inicial [N]
    s_trabalho: float = 10.0   # Curso de tração [mm]
    temp_c: float = 20.0
    tau_adm: Optional[float] = None


class CalculadoraMolaTracao:
    def __init__(self, dados: MolaTracaoInput) -> None:
        self.inp = dados

    def calcular(self) -> Dict[str, object]:
        inp = self.inp
        d, D, n = inp.d, inp.D, inp.n
        w = D / d
        G = inp.material.shear_modulus(inp.temp_c)
        k = (w + 0.5) / (w - 0.75)

        R = (G * (d ** 4)) / (8.0 * (D ** 3) * n)
        F_max = inp.F0 + R * inp.s_trabalho
        tau_0 = (8.0 * D * inp.F0) / (math.pi * (d ** 3))
        tau_max = (8.0 * D * F_max) / (math.pi * (d ** 3))
        tau_k_max = k * tau_max

        # Estimativa de tensão de flexão no gancho (raio médio ~ D/2)
        k_gancho = (4.0 * w ** 2 - w - 1.0) / (4.0 * w * (w - 1.0))
        sigma_gancho = k_gancho * (16.0 * D * F_max) / (math.pi * (d ** 3))

        tau_adm = inp.tau_adm if inp.tau_adm is not None else inp.material.tau_adm_padrao
        alertas = []
        if not (4.0 <= w <= 20.0):
            alertas.append(f"Índice w={w:.2f} fora da faixa usual (4 a 20).")
        if tau_max > tau_adm:
            alertas.append(f"Tensão nominal de cisalhamento ({tau_max:.1f} MPa) > tau_adm ({tau_adm:.1f} MPa).")

        return {
            "tipo": "Tração",
            "projeto": inp.nome_projeto,
            "material": inp.material.nome,
            "temperatura_C": inp.temp_c,
            "G_MPa": round(G, 1),
            "R_N_mm": round(R, 3),
            "w": round(w, 3),
            "F0_N": round(inp.F0, 2),
            "F_max_N": round(F_max, 2),
            "L_max_mm": round(inp.L0 + inp.s_trabalho, 2),
            "tau_0_MPa": round(tau_0, 2),
            "tau_max_MPa": round(tau_max, 2),
            "tau_k_max_MPa": round(tau_k_max, 2),
            "sigma_gancho_MPa": round(sigma_gancho, 2),
            "alertas": alertas,
        }


# ---------------------------------------------------------------------------
# 3. MOLA DE TORÇÃO (EN 13906-3)
# ---------------------------------------------------------------------------
@dataclass
class MolaTorcaoInput:
    nome_projeto: str
    material: MaterialMola
    d: float
    D: float
    n: float
    angulo_graus: float        # Ângulo de deflexão [°]
    braco_mm: float = 20.0     # Comprimento do braço de alavanca [mm]
    temp_c: float = 20.0
    sigma_adm: Optional[float] = None


class CalculadoraMolaTorcao:
    def __init__(self, dados: MolaTorcaoInput) -> None:
        self.inp = dados

    def calcular(self) -> Dict[str, object]:
        inp = self.inp
        d, D, n = inp.d, inp.D, inp.n
        w = D / d
        E = inp.material.young_modulus(inp.temp_c)

        # Taxa angular R_M [N·mm / rad] e [N·mm / grau]
        R_rad = (E * (d ** 4)) / (64.0 * D * n)
        R_grau = R_rad * (math.pi / 180.0)
        angulo_rad = math.radians(inp.angulo_graus)

        momento = R_rad * angulo_rad
        forca_braco = momento / inp.braco_mm if inp.braco_mm > 0 else 0.0

        # Fator de correção de flexão (lado interno da espira)
        k_i = (4.0 * w ** 2 - w - 1.0) / (4.0 * w * (w - 1.0))
        sigma_nom = (32.0 * momento) / (math.pi * (d ** 3))
        sigma_max = k_i * sigma_nom

        sigma_adm = inp.sigma_adm if inp.sigma_adm is not None else inp.material.sigma_adm_padrao
        alertas = []
        if sigma_max > sigma_adm:
            alertas.append(f"Tensão de flexão ({sigma_max:.1f} MPa) > sigma_adm ({sigma_adm:.1f} MPa).")

        return {
            "tipo": "Torção",
            "projeto": inp.nome_projeto,
            "material": inp.material.nome,
            "temperatura_C": inp.temp_c,
            "E_MPa": round(E, 1),
            "R_Nmm_grau": round(R_grau, 3),
            "w": round(w, 3),
            "momento_Nmm": round(momento, 2),
            "forca_braco_N": round(forca_braco, 2),
            "sigma_nom_MPa": round(sigma_nom, 2),
            "sigma_max_MPa": round(sigma_max, 2),
            "k_interno": round(k_i, 4),
            "alertas": alertas,
        }


# ---------------------------------------------------------------------------
# 4. MOLA PRATO / BELLEVILLE (DIN 2092)
# ---------------------------------------------------------------------------
@dataclass
class MolaPratoInput:
    nome_projeto: str
    material: MaterialMola
    De: float                  # Diâmetro externo [mm]
    Di: float                  # Diâmetro interno [mm]
    t: float                   # Espessura da chapa [mm]
    h0: float                  # Altura interna livre (L0 - t) [mm]
    s: float                   # Deflexão desejada por prato [mm]
    empilhamento_serie: int = 1
    empilhamento_paralelo: int = 1
    temp_c: float = 20.0
    sigma_adm: Optional[float] = None
    serie: SerieMolaPrato = SerieMolaPrato.SERIE_B


class CalculadoraMolaPrato:
    def __init__(self, dados: MolaPratoInput) -> None:
        self.inp = dados

    def _constantes(self) -> Tuple[float, float, float]:
        delta = self.inp.De / self.inp.Di
        ln_d = math.log(delta)
        c1 = (1.0 / math.pi) * (((delta - 1.0) / delta) ** 2) / ((delta + 1.0) / (delta - 1.0) - 2.0 / ln_d)
        c2 = (1.0 / math.pi) * (6.0 / ln_d) * (((delta - 1.0) / ln_d) - 1.0)
        c3 = (1.0 / math.pi) * (6.0 / ln_d) * ((delta - 1.0) / 2.0)
        return c1, c2, c3

    def forca_em_deflexao(self, s_prato: float, E: float) -> float:
        t, h0, De, nu = self.inp.t, self.inp.h0, self.inp.De, self.inp.material.poisson
        c1, _, _ = self._constantes()
        fator = (4.0 * E) / (1.0 - nu ** 2) * (t ** 4) / (c1 * (De ** 2))
        s_t = s_prato / t
        h_t = h0 / t
        return fator * s_t * ((h_t - s_t) * (h_t - 0.5 * s_t) + 1.0)

    def calcular(self) -> Dict[str, object]:
        inp = self.inp
        E = inp.material.young_modulus(inp.temp_c)
        c1, c2, c3 = self._constantes()
        nu = inp.material.poisson

        F_prato = self.forca_em_deflexao(inp.s, E)
        F_total = F_prato * inp.empilhamento_paralelo
        s_total = inp.s * inp.empilhamento_serie

        # Tensão crítica no bordo interno superior (compressão) e inferior (tração)
        fator_sig = (4.0 * E) / (1.0 - nu ** 2) * (inp.t ** 2) / (c1 * (inp.De ** 2))
        s_t = inp.s / inp.t
        h_t = inp.h0 / inp.t
        sigma_om = -fator_sig * s_t * (c2 * (h_t - 0.5 * s_t) + c3)
        sigma_um = -fator_sig * s_t * (c2 * (h_t - 0.5 * s_t) - c3)

        sigma_adm = inp.sigma_adm if inp.sigma_adm is not None else inp.material.sigma_adm_padrao
        razao_h0_t = inp.h0 / inp.t
        if razao_h0_t <= 0.5:
            perfil_curva = "Quase linear (típico Série A)"
        elif razao_h0_t <= 1.0:
            perfil_curva = "Moderadamente degressiva (típico Série B)"
        elif razao_h0_t < math.sqrt(2.0):
            perfil_curva = "Fortemente degressiva (típico Série C)"
        else:
            perfil_curva = "Com trecho de rigidez negativa (snapping / inversão)"

        alertas = []
        if inp.s > inp.h0:
            alertas.append(f"Deflexão por prato ({inp.s:.2f} mm) excede a altura livre h0={inp.h0:.2f} mm.")
        if max(abs(sigma_om), abs(sigma_um)) > sigma_adm:
            alertas.append("Tensão calculada no prato excede sigma_adm.")

        return {
            "tipo": "Mola Prato (Belleville)",
            "projeto": inp.nome_projeto,
            "material": inp.material.nome,
            "temperatura_C": inp.temp_c,
            "serie": inp.serie.value,
            "razao_h0_t": round(razao_h0_t, 3),
            "perfil_curva": perfil_curva,
            "E_MPa": round(E, 1),
            "F_prato_N": round(F_prato, 2),
            "F_conjunto_N": round(F_total, 2),
            "s_conjunto_mm": round(s_total, 2),
            "sigma_superior_MPa": round(sigma_om, 2),
            "sigma_inferior_MPa": round(sigma_um, 2),
            "alertas": alertas,
        }
