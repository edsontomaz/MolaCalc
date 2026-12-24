from __future__ import annotations

import math
from typing import Dict, Literal
from scipy.optimize import minimize

from molas_engine import (
    CalculadoraMolaCompressao,
    CondicaoAssentamento,
    MaterialMola,
    MolaCompressaoInput,
    TipoExtremidade,
    TipoFabricacao,
)


def otimizar_mola_compressao(
    material: MaterialMola,
    temp_c: float,
    F2_alvo: float,
    s2: float,
    objetivo: Literal["massa", "tensao"] = "massa",
    fator_seguranca: float = 1.0,
    d_bounds=(1.0, 16.0),
    D_bounds=(10.0, 120.0),
    n_bounds=(2.5, 20.0),
    L0_bounds=(30.0, 260.0),
    tau_adm: float | None = None,
    assentamento: CondicaoAssentamento = CondicaoAssentamento.ENGASTADA_ENGASTADA,
) -> Dict[str, object]:
    """Otimiza d, D, n e L0 via SLSQP para atingir F2_alvo em s2."""
    G = material.shear_modulus(temp_c)
    E = material.young_modulus(temp_c)
    tau_lim = tau_adm if tau_adm is not None else material.tau_adm_padrao
    fs = max(fator_seguranca, 1.0)
    tau_lim_efetivo = tau_lim / fs

    def criar_calc(x):
        d, D, n, L0 = x
        inp = MolaCompressaoInput(
            nome_projeto="Otimizada",
            material=material,
            d=float(d), D=float(D), n=float(n), L0=float(L0),
            s1=0.0, s2=s2, temp_c=temp_c,
            fabricacao=TipoFabricacao.FRIO,
            extremidade=TipoExtremidade.FECHADA_RETIFICADA,
            assentamento=assentamento,
            tau_adm=tau_lim,
            fator_seguranca=fs,
        )
        return CalculadoraMolaCompressao(inp)

    def func_objetivo(x):
        calc = criar_calc(x)
        if objetivo == "massa":
            return calc.massa_kg()
        res = calc.calcular()
        return res["pontos"]["P2"]["tau_MPa"]

    def restricoes_igualdade_forca(x):
        d, D, n, _ = x
        R = (G * (d ** 4)) / (8.0 * (D ** 3) * n)
        return (R * s2 - F2_alvo) / max(F2_alvo, 1.0)

    def constr_tensao(x):
        d, D, n, _ = x
        R = (G * (d ** 4)) / (8.0 * (D ** 3) * n)
        F2 = R * s2
        tau = (8.0 * D * F2) / (math.pi * (d ** 3))
        return (tau_lim_efetivo - tau) / tau_lim_efetivo

    def constr_w_min(x):
        d, D, _, _ = x
        return (D / d) - 4.0

    def constr_w_max(x):
        d, D, _, _ = x
        return 20.0 - (D / d)

    def constr_folga(x):
        calc = criar_calc(x)
        sn = calc.inp.L0 - (calc.comprimento_solido() + calc.folga_minima_sa())
        return sn - s2

    def constr_flambagem(x):
        calc = criar_calc(x)
        sK = calc.deflexao_flambagem(G, E)
        if sK is None:
            return 10.0  # Incondicionalmente estável
        return sK - s2

    x0 = [
        0.5 * (d_bounds[0] + d_bounds[1]),
        0.5 * (D_bounds[0] + D_bounds[1]),
        0.5 * (n_bounds[0] + n_bounds[1]),
        max(s2 + 40.0, 0.5 * (L0_bounds[0] + L0_bounds[1])),
    ]

    sol = minimize(
        func_objetivo,
        x0,
        method="SLSQP",
        bounds=[d_bounds, D_bounds, n_bounds, L0_bounds],
        constraints=[
            {"type": "eq", "fun": restricoes_igualdade_forca},
            {"type": "ineq", "fun": constr_tensao},
            {"type": "ineq", "fun": constr_w_min},
            {"type": "ineq", "fun": constr_w_max},
            {"type": "ineq", "fun": constr_folga},
            {"type": "ineq", "fun": constr_flambagem},
        ],
        options={"maxiter": 250, "ftol": 1e-6},
    )

    calc_final = criar_calc(sol.x)
    return {
        "sucesso": bool(sol.success),
        "mensagem": sol.message,
        "resultado": calc_final.calcular(),
        "calculadora": calc_final,
    }


from typing import List, Sequence, Tuple

# Lista de referência de bitolas métricas comuns de fio de mola (EN 10270 / DIN 2076) [mm].
# Pode ser substituída por qualquer lista personalizada do seu estoque/fornecedor.
BITOLAS_COMERCIAIS_MM: Tuple[float, ...] = (
    0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.5, 1.6, 1.8,
    2.0, 2.2, 2.5, 2.8, 3.0, 3.2, 3.5, 3.6, 4.0, 4.2, 4.5, 4.8,
    5.0, 5.5, 5.6, 6.0, 6.3, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5,
    10.0, 10.5, 11.0, 12.0, 12.5, 13.0, 14.0, 15.0, 16.0,
)


def _candidatas_bitola(
    d_continuo: float,
    bitolas: Sequence[float],
    modo: Literal["auto", "mais_proxima", "acima"] = "auto",
) -> List[float]:
    ordenadas = sorted(set(float(b) for b in bitolas))
    if not ordenadas:
        return [d_continuo]

    if modo == "mais_proxima":
        return [min(ordenadas, key=lambda b: abs(b - d_continuo))]

    acima = [b for b in ordenadas if b >= d_continuo]
    if modo == "acima":
        return [acima[0]] if acima else [ordenadas[-1]]

    # Modo "auto": testa a bitola imediatamente abaixo e a imediatamente acima
    abaixo = [b for b in ordenadas if b <= d_continuo]
    candidatas: List[float] = []
    if abaixo:
        candidatas.append(abaixo[-1])
    if acima and (not candidatas or acima[0] != candidatas[0]):
        candidatas.append(acima[0])
    return candidatas or [ordenadas[-1]]


def otimizar_com_bitola_comercial(
    material: MaterialMola,
    temp_c: float,
    F2_alvo: float,
    s2: float,
    objetivo: Literal["massa", "tensao"] = "massa",
    fator_seguranca: float = 1.0,
    d_bounds=(1.0, 16.0),
    D_bounds=(10.0, 120.0),
    n_bounds=(2.5, 20.0),
    L0_bounds=(30.0, 260.0),
    tau_adm: float | None = None,
    assentamento: CondicaoAssentamento = CondicaoAssentamento.ENGASTADA_ENGASTADA,
    bitolas: Sequence[float] = BITOLAS_COMERCIAIS_MM,
    modo_arredondamento: Literal["auto", "mais_proxima", "acima"] = "auto",
) -> Dict[str, object]:
    """
    1) Roda a otimização contínua (SLSQP) para encontrar d ideal.
    2) Seleciona a(s) bitola(s) comercial(is) mais próxima(s) dentro de d_bounds.
    3) Fixa d e recalcula (D, n, L0) automaticamente via SLSQP para manter F2_alvo em s2.
    """
    sol_cont = otimizar_mola_compressao(
        material=material,
        temp_c=temp_c,
        F2_alvo=F2_alvo,
        s2=s2,
        objetivo=objetivo,
        fator_seguranca=fator_seguranca,
        d_bounds=d_bounds,
        D_bounds=D_bounds,
        n_bounds=n_bounds,
        L0_bounds=L0_bounds,
        tau_adm=tau_adm,
        assentamento=assentamento,
    )
    res_cont = sol_cont["resultado"]
    d_ideal = float(res_cont["geometria"]["d_mm"])
    D_init = float(res_cont["geometria"]["D_mm"])
    n_init = float(res_cont["geometria"]["n"])
    L0_init = float(res_cont["geometria"]["L0_mm"])

    bitolas_validas = [b for b in bitolas if d_bounds[0] <= b <= d_bounds[1]] or list(bitolas)
    candidatas = _candidatas_bitola(d_ideal, bitolas_validas, modo=modo_arredondamento)

    G = material.shear_modulus(temp_c)
    E = material.young_modulus(temp_c)
    tau_lim = tau_adm if tau_adm is not None else material.tau_adm_padrao
    fs = max(fator_seguranca, 1.0)
    tau_lim_efetivo = tau_lim / fs

    melhor = None
    melhor_score = float("inf")

    for d_fixo in candidatas:
        def criar_calc_fixo(y):
            D, n, L0 = y
            inp = MolaCompressaoInput(
                nome_projeto=f"Otimizada (d = {d_fixo:.2f} mm)",
                material=material,
                d=float(d_fixo), D=float(D), n=float(n), L0=float(L0),
                s1=0.0, s2=s2, temp_c=temp_c,
                fabricacao=TipoFabricacao.FRIO,
                extremidade=TipoExtremidade.FECHADA_RETIFICADA,
                assentamento=assentamento,
                tau_adm=tau_lim,
                fator_seguranca=fs,
            )
            return CalculadoraMolaCompressao(inp)

        def func_obj(y):
            calc = criar_calc_fixo(y)
            if objetivo == "massa":
                return calc.massa_kg()
            return calc.calcular()["pontos"]["P2"]["tau_MPa"]

        def eq_forca(y):
            D, n, _ = y
            R = (G * (d_fixo ** 4)) / (8.0 * (D ** 3) * n)
            return (R * s2 - F2_alvo) / max(F2_alvo, 1.0)

        def constr_tensao(y):
            D, n, _ = y
            R = (G * (d_fixo ** 4)) / (8.0 * (D ** 3) * n)
            tau = (8.0 * D * (R * s2)) / (math.pi * (d_fixo ** 3))
            return (tau_lim_efetivo - tau) / tau_lim_efetivo

        def constr_w_min(y):
            D, _, _ = y
            return (D / d_fixo) - 4.0

        def constr_w_max(y):
            D, _, _ = y
            return 20.0 - (D / d_fixo)

        def constr_folga(y):
            calc = criar_calc_fixo(y)
            sn = calc.inp.L0 - (calc.comprimento_solido() + calc.folga_minima_sa())
            return sn - s2

        def constr_flambagem(y):
            calc = criar_calc_fixo(y)
            sK = calc.deflexao_flambagem(G, E)
            return 10.0 if sK is None else (sK - s2)

        D_start = min(max(D_init, max(D_bounds[0], 4.5 * d_fixo)), min(D_bounds[1], 19.5 * d_fixo))
        n_est = (G * (d_fixo ** 4) * s2) / (8.0 * (D_start ** 3) * max(F2_alvo, 1.0))
        n_start = min(max(n_est, n_bounds[0]), n_bounds[1])
        L0_start = min(max(L0_init, s2 + (n_start + 3.0) * d_fixo + 10.0), L0_bounds[1])
        y0 = [D_start, n_start, L0_start]

        sol = minimize(
            func_obj,
            y0,
            method="SLSQP",
            bounds=[D_bounds, n_bounds, L0_bounds],
            constraints=[
                {"type": "eq", "fun": eq_forca},
                {"type": "ineq", "fun": constr_tensao},
                {"type": "ineq", "fun": constr_w_min},
                {"type": "ineq", "fun": constr_w_max},
                {"type": "ineq", "fun": constr_folga},
                {"type": "ineq", "fun": constr_flambagem},
            ],
            options={"maxiter": 250, "ftol": 1e-6},
        )

        calc_cand = criar_calc_fixo(sol.x)
        res_cand = calc_cand.calcular()
        sem_alertas = len(res_cand["alertas"]) == 0
        erro_forca = abs(res_cand["pontos"]["P2"]["F_N"] - F2_alvo) / max(F2_alvo, 1.0)
        viavel = sem_alertas and (erro_forca <= 0.02)
        metrica = res_cand["massa_kg"] if objetivo == "massa" else res_cand["pontos"]["P2"]["tau_MPa"]

        score = metrica if viavel else (metrica + 1e6 + 1e5 * erro_forca)
        if score < melhor_score:
            melhor_score = score
            melhor = {
                "sucesso": bool(viavel),
                "mensagem": sol.message,
                "d_continuo_mm": round(d_ideal, 3),
                "d_comercial_mm": float(d_fixo),
                "resultado_continuo": res_cont,
                "resultado": res_cand,
                "calculadora": calc_cand,
            }

    return melhor
