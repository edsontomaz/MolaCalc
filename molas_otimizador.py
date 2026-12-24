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
        return (tau_lim - tau) / tau_lim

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
