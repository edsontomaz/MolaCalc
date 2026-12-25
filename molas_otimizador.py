from __future__ import annotations

import math
from typing import Dict, List, Literal, Optional, Tuple
from scipy.optimize import minimize

from molas_engine import (
    BANCO_MATERIAIS,
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
    CondicaoAssentamento,
    MaterialMola,
    MolaCompressaoInput,
    MolaPratoInput,
    MolaTorcaoInput,
    MolaTracaoInput,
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


# Catálogo ilustrativo de pratos DIN 2093: (De, Di, t, h0) [mm]
CATALOGO_PRATOS_DIN2093: List[Tuple[float, float, float, float]] = [
    (20.0, 10.2, 1.0, 0.55),
    (25.0, 12.2, 1.5, 0.55),
    (31.5, 16.3, 1.75, 0.70),
    (40.0, 20.4, 2.0, 0.90),
    (50.0, 25.4, 2.5, 1.25),
    (63.0, 31.0, 3.0, 1.80),
    (80.0, 40.5, 3.0, 2.20),
    (80.0, 40.5, 4.0, 2.20),
    (100.0, 51.0, 4.0, 2.80),
    (100.0, 51.0, 5.0, 2.80),
]


def _massa_espiral_aprox(d: float, D: float, n_total: float, densidade_kg_dm3: float) -> float:
    """Massa aproximada do corpo helicoidal [kg] para d, D [mm] e densidade [kg/dm³]."""
    volume_mm3 = (math.pi * D * n_total) * (math.pi * (d ** 2) / 4.0)
    return volume_mm3 * (densidade_kg_dm3 * 1e-6)


# =============================================================================
# 2. OTIMIZAÇÃO — MOLA DE TRAÇÃO (EN 13906-2)
# =============================================================================
def otimizar_mola_tracao(
    material: MaterialMola,
    F_max_alvo_N: float,
    s_trabalho_mm: float,
    F0_N: float = 0.0,
    temp_c: float = 20.0,
    fs: float = 1.25,
    objetivo: str = "massa",  # "massa" ou "tensao"
    d_bounds: Tuple[float, float] = (0.5, 16.0),
    D_bounds: Tuple[float, float] = (6.0, 160.0),
    n_bounds: Tuple[float, float] = (3.0, 40.0),
    tau_adm_override: Optional[float] = None,
) -> Dict[str, object]:
    """Busca (d, D, n) ótimos para atingir F_max_alvo_N em s_trabalho_mm."""
    tau_adm_lim = (tau_adm_override or material.tau_adm_padrao) / max(fs, 1.0)
    G = material.shear_modulus(temp_c)
    R_alvo = (F_max_alvo_N - F0_N) / max(s_trabalho_mm, 1e-6)

    def _montar_calc(x) -> CalculadoraMolaTracao:
        d, D, n = float(x[0]), float(x[1]), float(x[2])
        L0_aprox = (n + 1.0) * d + 2.0 * D
        inp = MolaTracaoInput(
            nome_projeto="Otimização Tração",
            material=material,
            d=d,
            D=D,
            n=n,
            L0=L0_aprox,
            F0=F0_N,
            s_trabalho=s_trabalho_mm,
            temp_c=temp_c,
        )
        return CalculadoraMolaTracao(inp)

    def _objetivo(x) -> float:
        d, D, n = float(x[0]), float(x[1]), float(x[2])
        if objetivo == "tensao":
            r = _montar_calc(x).calcular()
            return max(float(r["tau_k_max_MPa"]), float(r["sigma_gancho_MPa"]))
        return _massa_espiral_aprox(d, D, n + 2.0, material.densidade)

    d0 = max(d_bounds[0], min(d_bounds[1], ((8.0 * 8.0 * F_max_alvo_N) / (math.pi * tau_adm_lim)) ** 0.5))
    D0 = max(D_bounds[0], min(D_bounds[1], 8.0 * d0))
    n0 = max(n_bounds[0], min(n_bounds[1], (G * (d0 ** 4)) / (8.0 * (D0 ** 3) * max(R_alvo, 1e-3))))

    restricoes = [
        {"type": "ineq", "fun": lambda x: float(_montar_calc(x).calcular()["F_max_N"]) - 0.99 * F_max_alvo_N},
        {"type": "ineq", "fun": lambda x: 1.01 * F_max_alvo_N - float(_montar_calc(x).calcular()["F_max_N"])},
        {"type": "ineq", "fun": lambda x: (x[1] / x[0]) - 4.0},
        {"type": "ineq", "fun": lambda x: 20.0 - (x[1] / x[0])},
        {"type": "ineq", "fun": lambda x: tau_adm_lim - float(_montar_calc(x).calcular()["tau_k_max_MPa"])},
    ]

    sol = minimize(
        _objetivo,
        x0=[d0, D0, n0],
        method="SLSQP",
        bounds=[d_bounds, D_bounds, n_bounds],
        constraints=restricoes,
        options={"maxiter": 300, "ftol": 1e-6},
    )

    calc_final = _montar_calc(sol.x)
    res_final = calc_final.calcular()
    return {
        "sucesso": bool(sol.success),
        "mensagem": sol.message,
        "calc": calc_final,
        "resultado": res_final,
        "massa_kg": round(_massa_espiral_aprox(sol.x[0], sol.x[1], sol.x[2] + 2.0, material.densidade), 4),
    }


# =============================================================================
# 3. OTIMIZAÇÃO — MOLA DE TORÇÃO (EN 13906-3)
# =============================================================================
def otimizar_mola_torcao(
    material: MaterialMola,
    momento_alvo_Nmm: float,
    angulo_graus: float,
    braco_mm: float = 30.0,
    temp_c: float = 20.0,
    fs: float = 1.25,
    objetivo: str = "massa",  # "massa" ou "tensao"
    d_bounds: Tuple[float, float] = (0.5, 16.0),
    D_bounds: Tuple[float, float] = (6.0, 160.0),
    n_bounds: Tuple[float, float] = (2.0, 40.0),
    sigma_adm_override: Optional[float] = None,
) -> Dict[str, object]:
    """Busca (d, D, n) ótimos para atingir momento_alvo_Nmm em angulo_graus."""
    sigma_base = sigma_adm_override if sigma_adm_override is not None else (material.tau_adm_padrao * 1.4)
    sigma_adm_lim = sigma_base / max(fs, 1.0)
    E = material.e_20 * (material.shear_modulus(temp_c) / material.g_20)
    R_alvo = momento_alvo_Nmm / max(angulo_graus, 1e-6)

    def _montar_calc(x) -> CalculadoraMolaTorcao:
        d, D, n = float(x[0]), float(x[1]), float(x[2])
        inp = MolaTorcaoInput(
            nome_projeto="Otimização Torção",
            material=material,
            d=d,
            D=D,
            n=n,
            angulo_graus=angulo_graus,
            braco_mm=braco_mm,
            temp_c=temp_c,
        )
        return CalculadoraMolaTorcao(inp)

    def _objetivo(x) -> float:
        d, D, n = float(x[0]), float(x[1]), float(x[2])
        if objetivo == "tensao":
            return float(_montar_calc(x).calcular()["sigma_max_MPa"])
        return _massa_espiral_aprox(d, D, n, material.densidade)

    d0 = max(d_bounds[0], min(d_bounds[1], ((32.0 * momento_alvo_Nmm) / (math.pi * sigma_adm_lim)) ** (1.0 / 3.0)))
    D0 = max(D_bounds[0], min(D_bounds[1], 8.0 * d0))
    n0 = max(n_bounds[0], min(n_bounds[1], (E * (d0 ** 4)) / (3670.0 * D0 * max(R_alvo, 1e-3))))

    restricoes = [
        {"type": "ineq", "fun": lambda x: float(_montar_calc(x).calcular()["momento_Nmm"]) - 0.99 * momento_alvo_Nmm},
        {"type": "ineq", "fun": lambda x: 1.01 * momento_alvo_Nmm - float(_montar_calc(x).calcular()["momento_Nmm"])},
        {"type": "ineq", "fun": lambda x: (x[1] / x[0]) - 4.0},
        {"type": "ineq", "fun": lambda x: 20.0 - (x[1] / x[0])},
        {"type": "ineq", "fun": lambda x: sigma_adm_lim - float(_montar_calc(x).calcular()["sigma_max_MPa"])},
    ]

    sol = minimize(
        _objetivo,
        x0=[d0, D0, n0],
        method="SLSQP",
        bounds=[d_bounds, D_bounds, n_bounds],
        constraints=restricoes,
        options={"maxiter": 300, "ftol": 1e-6},
    )

    calc_final = _montar_calc(sol.x)
    res_final = calc_final.calcular()
    return {
        "sucesso": bool(sol.success),
        "mensagem": sol.message,
        "calc": calc_final,
        "resultado": res_final,
        "massa_kg": round(_massa_espiral_aprox(sol.x[0], sol.x[1], sol.x[2], material.densidade), 4),
    }


# =============================================================================
# 4. OTIMIZAÇÃO — MOLA PRATO (DIN 2092 / 2093) — Busca discreta em catálogo
# =============================================================================
def otimizar_mola_prato(
    material: MaterialMola,
    F_alvo_N: float,
    s_total_alvo_mm: float,
    temp_c: float = 20.0,
    max_serie: int = 8,
    max_paralelo: int = 4,
    De_max_mm: Optional[float] = None,
    catalogo: Optional[List[Tuple[float, float, float, float]]] = None,
    tolerancia_forca_pct: float = 15.0,
) -> Dict[str, object]:
    """Testa pratos comerciais DIN 2093 combinados com (Série × Paralelo)."""
    lista_pratos = catalogo if catalogo is not None else CATALOGO_PRATOS_DIN2093
    candidatos: List[Dict[str, object]] = []

    for De, Di, t, h0 in lista_pratos:
        if De_max_mm is not None and De > De_max_mm:
            continue

        for n_s in range(1, max_serie + 1):
            s_prato = s_total_alvo_mm / n_s
            if s_prato > 0.95 * h0:
                continue

            for n_p in range(1, max_paralelo + 1):
                inp = MolaPratoInput(
                    nome_projeto=f"DIN 2093 {De:g}×{Di:g}×{t:g} ({n_s}S×{n_p}P)",
                    material=material,
                    De=De,
                    Di=Di,
                    t=t,
                    h0=h0,
                    s=s_prato,
                    empilhamento_serie=n_s,
                    empilhamento_paralelo=n_p,
                    temp_c=temp_c,
                )
                calc = CalculadoraMolaPrato(inp)
                res = calc.calcular()

                ok_tensao = not any("σ_adm" in a or "sigma_adm" in a for a in res.get("alertas", []))
                if not ok_tensao:
                    continue

                F_conj = float(res["F_conjunto_N"])
                erro_pct = abs(F_conj - F_alvo_N) / max(F_alvo_N, 1e-6) * 100.0
                sigma_pico = max(abs(float(res["sigma_superior_MPa"])), abs(float(res["sigma_inferior_MPa"])))

                candidatos.append({
                    "De_mm": De,
                    "Di_mm": Di,
                    "t_mm": t,
                    "h0_mm": h0,
                    "arranjo": f"{n_s}S × {n_p}P",
                    "total_pratos": n_s * n_p,
                    "s_prato_mm": round(s_prato, 3),
                    "F_conjunto_N": round(F_conj, 2),
                    "erro_forca_pct": round(erro_pct, 2),
                    "sigma_pico_MPa": round(sigma_pico, 1),
                    "L0_pilha_mm": round(n_s * (h0 + n_p * t), 2),
                    "calc": calc,
                    "resultado": res,
                })

    aprovados = [c for c in candidatos if c["erro_forca_pct"] <= tolerancia_forca_pct]
    ranking = sorted(
        aprovados if aprovados else candidatos,
        key=lambda c: (c["erro_forca_pct"], c["total_pratos"], c["sigma_pico_MPa"]),
    )

    return {
        "sucesso": len(aprovados) > 0,
        "melhor": ranking[0] if ranking else None,
        "ranking": ranking[:10],
        "mensagem": (
            f"{len(aprovados)} combinações dentro de ±{tolerancia_forca_pct:.0f}% da força alvo."
            if aprovados
            else "Nenhuma combinação dentro da tolerância de força; exibindo as mais próximas sem exceder σ_adm."
        ),
    }


if __name__ == "__main__":
    print("=" * 72)
    print("TESTES RÁPIDOS — TRAÇÃO, TORÇÃO E MOLA PRATO")
    print("=" * 72)
    mat_trac = BANCO_MATERIAIS["EN_10270_1_SH"]
    out_trac = otimizar_mola_tracao(mat_trac, F_max_alvo_N=250.0, s_trabalho_mm=20.0, F0_N=20.0)
    print(f"Tração: sucesso={out_trac['sucesso']} | massa={out_trac['massa_kg']} kg")

    out_torc = otimizar_mola_torcao(mat_trac, momento_alvo_Nmm=1500.0, angulo_graus=90.0, braco_mm=30.0)
    print(f"Torção: sucesso={out_torc['sucesso']} | massa={out_torc['massa_kg']} kg")

    mat_prato = BANCO_MATERIAIS["EN_10270_2_VD"]
    out_prato = otimizar_mola_prato(mat_prato, F_alvo_N=9000.0, s_total_alvo_mm=3.0, temp_c=60.0)
    print(f"Prato: {out_prato['mensagem']}")
