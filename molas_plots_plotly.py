from __future__ import annotations

import math
import numpy as np
import plotly.graph_objects as go

from molas_engine import (
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
)


def plotly_forca_deflexao(calc: CalculadoraMolaCompressao) -> go.Figure:
    res = calc.calcular()
    g = res["geometria"]
    R = res["constantes"]["R_N_mm"]
    sc = g["sc_mm"]
    sn = g["sn_mm"]
    s1 = res["pontos"]["P1"]["s_mm"]
    s2 = res["pontos"]["P2"]["s_mm"]

    s_vals = np.linspace(0.0, sc, 250)
    f_vals = R * s_vals
    l_vals = g["L0_mm"] - s_vals

    fig = go.Figure()

    # Curva principal F x s com altura L no tooltip
    fig.add_trace(
        go.Scatter(
            x=s_vals,
            y=f_vals,
            mode="lines",
            name=f"R = {R:.2f} N/mm ({res['temperatura_C']} °C)",
            line=dict(color="#1f77b4", width=2.8),
            customdata=np.column_stack((l_vals,)),
            hovertemplate=(
                "<b>Deflexão (s):</b> %{x:.2f} mm<br>"
                "<b>Altura (L):</b> %{customdata[0]:.2f} mm<br>"
                "<b>Força (F):</b> %{y:.2f} N<extra></extra>"
            ),
        )
    )

    # Pontos de operação P1 e P2
    fig.add_trace(
        go.Scatter(
            x=[s1, s2],
            y=[R * s1, R * s2],
            mode="markers+text",
            name="Pontos de trabalho",
            text=[f"P1 ({R*s1:.0f} N)", f"P2 ({R*s2:.0f} N)"],
            textposition="top left",
            marker=dict(color="#2ca02c", size=10, line=dict(color="white", width=1.5)),
            hovertemplate=(
                "<b>%{text}</b><br>"
                "s = %{x:.2f} mm<br>"
                "F = %{y:.2f} N<extra></extra>"
            ),
        )
    )

    # Linhas de limite seguro (sn) e bloco (sc)
    fig.add_vline(
        x=sn,
        line_dash="dash",
        line_color="#ff7f0e",
        annotation_text=f"sn = {sn:.1f} mm",
        annotation_position="top left",
    )
    fig.add_vline(
        x=sc,
        line_dash="dot",
        line_color="#d62728",
        annotation_text=f"sc = {sc:.1f} mm",
        annotation_position="top right",
    )

    fig.update_layout(
        title=dict(text=f"Curva Força × Deflexão — {res['projeto']}", x=0.0, xanchor="left"),
        xaxis_title="Deflexão s [mm]",
        yaxis_title="Força F [N]",
        hovermode="closest",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=90),
        height=420,
    )
    return fig


def plotly_modulo_temperatura(
    calc: CalculadoraMolaCompressao,
    t_min: float = 20.0,
    t_max: float = 550.0,
) -> go.Figure:
    mat = calc.inp.material
    if mat.curva_g_temp:
        t_min = max(t_min, min(t for t, _ in mat.curva_g_temp))
        t_max = min(t_max, max(t for t, _ in mat.curva_g_temp))
    temps = np.linspace(t_min, t_max, 150)
    g_vals = [mat.shear_modulus(float(t)) for t in temps]
    queda_pct = [(g / mat.g_20 - 1.0) * 100.0 for g in g_vals]

    t_op = calc.inp.temp_c
    g_op = mat.shear_modulus(t_op)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=temps,
            y=g_vals,
            mode="lines",
            name=f"G(T) — {mat.nome}",
            line=dict(color="#9467bd", width=2.8),
            customdata=np.column_stack((queda_pct,)),
            hovertemplate=(
                "<b>T:</b> %{x:.0f} °C<br>"
                "<b>G(T):</b> %{y:.0f} MPa<br>"
                "<b>Variação vs 20 °C:</b> %{customdata[0]:.2f}%<extra></extra>"
            ),
        )
    )

    if mat.curva_g_temp and not (t_min <= t_op <= t_max):
        fig.add_annotation(text="Temperatura de operação fora da curva cadastrada", x=0.5, y=1, xref="paper", yref="paper", showarrow=False)
    else:
        fig.add_trace(
        go.Scatter(
            x=[t_op],
            y=[g_op],
            mode="markers+text",
            name="Operação atual",
            text=[f"{t_op:.0f} °C ({g_op:.0f} MPa)"],
            textposition="bottom center",
            marker=dict(color="#d62728", size=11, line=dict(color="white", width=1.5)),
            hovertemplate=(
                "<b>Ponto de operação</b><br>"
                "T = %{x:.0f} °C<br>"
                "G = %{y:.0f} MPa<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=dict(text="Variação do Módulo de Cisalhamento G(T)", x=0.0, xanchor="left"),
        xaxis_title="Temperatura T [°C]",
        yaxis_title="Módulo G [MPa]",
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=90),
        height=420,
    )
    return fig


def plotly_limite_flambagem(calc: CalculadoraMolaCompressao) -> go.Figure:
    res = calc.calcular()
    G = res["constantes"]["G_MPa"]
    E = res["constantes"]["E_MPa"]
    rel = G / E

    # Curva limite teórica EN 13906-1: sK/L0 vs (nu * L0 / D)
    lambdas = np.linspace(2.64, 9.0, 350)
    valid_l = []
    sk_l0 = []
    for lam in lambdas:
        termo = ((1.0 - rel) / (0.5 + rel)) * (math.pi / lam) ** 2
        if 1.0 - termo >= 0.0:
            val = (0.5 / (1.0 - rel)) * (1.0 - math.sqrt(1.0 - termo))
            if 0.0 <= val <= 1.0:
                valid_l.append(lam)
                sk_l0.append(val)

    lam_op = res["flambagem"]["lambda_nu"]
    s_l0_op = res["flambagem"]["s2_sobre_L0"]
    estavel = res["flambagem"]["estavel"]
    cor_pt = "#2ca02c" if estavel else "#d62728"
    status_txt = "Estável" if estavel else "Risco de flambagem"

    fig = go.Figure()

    # Região de flambagem sombreada
    fig.add_trace(
        go.Scatter(
            x=valid_l + valid_l[::-1],
            y=sk_l0 + [1.0] * len(valid_l),
            fill="toself",
            fillcolor="rgba(214, 39, 40, 0.12)",
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="Região de flambagem",
        )
    )

    # Curva limite
    fig.add_trace(
        go.Scatter(
            x=valid_l,
            y=sk_l0,
            mode="lines",
            name="Limite teórico EN 13906-1",
            line=dict(color="#111111", width=2.4),
            hovertemplate="ν·L₀/D = %{x:.2f}<br>sK/L₀ = %{y:.3f}<extra></extra>",
        )
    )

    # Ponto atual da mola
    fig.add_trace(
        go.Scatter(
            x=[lam_op],
            y=[s_l0_op],
            mode="markers+text",
            name=f"Mola atual ({status_txt})",
            text=[f"({lam_op:.2f}, {s_l0_op:.2f})"],
            textposition="top center",
            marker=dict(color=cor_pt, size=12, line=dict(color="white", width=1.5)),
            hovertemplate=(
                f"<b>{status_txt}</b><br>"
                "ν·L₀/D = %{x:.3f}<br>"
                "s₂/L₀ = %{y:.4f}<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=dict(text="Verificação de Flambagem (EN 13906-1)", x=0.0, xanchor="left"),
        xaxis_title="Esbeltez efetiva  ν · L₀ / D",
        yaxis_title="Deflexão relativa  s / L₀",
        xaxis=dict(range=[0.0, max(9.0, lam_op + 0.8)]),
        yaxis=dict(range=[0.0, 1.0]),
        hovermode="closest",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=90),
        height=430,
    )
    return fig


def plotly_diagrama_goodman(calc: CalculadoraMolaCompressao) -> go.Figure:
    res = calc.calcular()
    gm = res["goodman"]
    x_joelho = gm["tau_kU_joelho_MPa"]
    y0 = gm["tau_kO_0_MPa"]
    ymax = gm["tau_kO_max_MPa"]

    cor_pt = "#2ca02c" if gm["aprovado_vida_infinita"] else "#d62728"
    status = "Dentro do envelope estimado (não validado)" if gm["aprovado_vida_infinita"] else "Fora do envelope"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[0.0, x_joelho, ymax, 0.0],
            y=[y0, ymax, ymax, 0.0],
            fill="toself",
            fillcolor="rgba(44, 160, 44, 0.14)",
            line=dict(color="rgba(0,0,0,0)"),
            hoverinfo="skip",
            name="Região segura (N = 10⁷)",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0.0, x_joelho, ymax],
            y=[y0, ymax, ymax],
            mode="lines",
            name="Limite superior τkO(10⁷)",
            line=dict(color="#22C55E", width=2.4),
            hovertemplate="τkU = %{x:.0f} MPa<br>τkO máx = %{y:.0f} MPa<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0.0, ymax],
            y=[0.0, ymax],
            mode="lines",
            name="Diagonal τkO = τkU",
            line=dict(color="#64748B", dash="dash", width=1.4),
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[gm["tau_kU_MPa"]],
            y=[gm["tau_kO_MPa"]],
            mode="markers+text",
            name=f"Mola atual ({status})",
            text=[f"Δτk = {gm['tau_kh_MPa']:.0f} MPa"],
            textposition="top center",
            marker=dict(color=cor_pt, size=12, line=dict(color="white", width=1.5)),
            hovertemplate=(
                f"<b>{status}</b><br>"
                "τkU = %{x:.1f} MPa<br>"
                "τkO = %{y:.1f} MPa<br>"
                f"Limite τkO = {gm['limite_tau_kO_MPa']:.1f} MPa<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        title=dict(text=f"Diagrama de Goodman (ref. N = 10⁷, d = {calc.inp.d:.1f} mm)", x=0.0, xanchor="left"),
        xaxis_title="Tensão mínima corrigida τkU [MPa]",
        yaxis_title="Tensão máxima corrigida τkO [MPa]",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=105),
        height=440,
    )
    return fig


def plotly_relaxacao_termica(calc: CalculadoraMolaCompressao) -> go.Figure:
    res = calc.calcular()
    tau_max = max(res["pontos"]["P2"]["tau_MPa"] * 1.25, 900.0)
    taus = np.linspace(200.0, tau_max, 120)

    fig = go.Figure()
    if res["relaxacao_48h"]["estimativa_fora_faixa"]:
        fig.add_annotation(text="Dados insuficientes para relaxação na condição de operação", x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
        return fig
    for temp, cor in ((20.0, "#1f77b4"), (40.0, "#ff7f0e"), (80.0, "#d62728")):
        ys = [calc.estimar_relaxacao_48h_pct(float(t), temp)["relaxacao_48h_pct"] for t in taus]
        fig.add_trace(
            go.Scatter(
                x=taus,
                y=ys,
                mode="lines",
                name=f"48 h — {int(temp)} °C",
                line=dict(color=cor, width=2.4),
                hovertemplate=f"<b>{int(temp)} °C</b><br>τ = %{{x:.0f}} MPa<br>ΔF/F ≈ %{{y:.2f}}%<extra></extra>",
            )
        )

    rx = res["relaxacao_48h"]
    fig.add_trace(
        go.Scatter(
            x=[rx["tau_MPa"]],
            y=[rx["relaxacao_48h_pct"]],
            mode="markers+text",
            name="Ponto atual",
            text=[f"≈ {rx['relaxacao_48h_pct']:.1f}%"],
            textposition="top left",
            marker=dict(color="#A855F7", size=11, line=dict(color="white", width=1.5)),
            hovertemplate=(
                f"<b>Operação ({rx['temperatura_C']} °C)</b><br>"
                "τ = %{x:.1f} MPa<br>"
                "ΔF/F ≈ %{y:.2f}%<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        title=dict(text="Relaxação Térmica Estimada (48 h — EN 13906-1)", x=0.0, xanchor="left"),
        xaxis_title="Tensão de cisalhamento inicial τ [MPa]",
        yaxis_title="Perda de força ΔF / F [%]",
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=105),
        height=440,
    )
    return fig


def plotly_tracao_forca_curso(calc: CalculadoraMolaTracao) -> go.Figure:
    res = calc.calcular()
    inp = calc.inp
    R = res["R_N_mm"]
    s_vals = np.linspace(0.0, max(inp.s_trabalho * 1.15, 1.0), 150)
    f_vals = inp.F0 + R * s_vals
    l_vals = inp.L0 + s_vals

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=s_vals,
            y=f_vals,
            mode="lines",
            name=f"R = {R:.2f} N/mm ({res['temperatura_C']} °C)",
            line=dict(color="#1f77b4", width=2.8),
            customdata=np.column_stack((l_vals,)),
            hovertemplate=(
                "<b>Extensão (s):</b> %{x:.2f} mm<br>"
                "<b>Comprimento (L):</b> %{customdata[0]:.2f} mm<br>"
                "<b>Força (F):</b> %{y:.2f} N<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0.0, inp.s_trabalho],
            y=[inp.F0, res["F_max_N"]],
            mode="markers+text",
            name="Pontos (F0 / Fmax)",
            text=[f"F0 ({inp.F0:.0f} N)", f"Fmax ({res['F_max_N']:.0f} N)"],
            textposition="top center",
            marker=dict(color="#2ca02c", size=10, line=dict(color="white", width=1.5)),
        )
    )
    fig.update_layout(
        title=dict(text=f"Tração: Força × Extensão — {res['projeto']}", x=0.0, xanchor="left"),
        xaxis_title="Extensão s [mm]",
        yaxis_title="Força F [N]",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=90),
        height=410,
    )
    return fig


def plotly_torcao_momento_angulo(calc: CalculadoraMolaTorcao) -> go.Figure:
    res = calc.calcular()
    inp = calc.inp
    r_grau = res["R_Nmm_grau"]
    ang_vals = np.linspace(0.0, max(inp.angulo_graus * 1.2, 10.0), 150)
    m_vals = r_grau * ang_vals

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=ang_vals,
            y=m_vals,
            mode="lines",
            name=f"R = {r_grau:.2f} N·mm/°",
            line=dict(color="#9467bd", width=2.8),
            hovertemplate="<b>Ângulo (α):</b> %{x:.1f}°<br><b>Momento (M):</b> %{y:.2f} N·mm<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[inp.angulo_graus],
            y=[res["momento_Nmm"]],
            mode="markers+text",
            name="Operação",
            text=[f"{res['momento_Nmm']:.1f} N·mm"],
            textposition="top left",
            marker=dict(color="#d62728", size=11, line=dict(color="white", width=1.5)),
        )
    )
    fig.update_layout(
        title=dict(text=f"Torção: Momento × Ângulo — {res['projeto']}", x=0.0, xanchor="left"),
        xaxis_title="Ângulo α [graus]",
        yaxis_title="Momento M [N·mm]",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=90),
        height=410,
    )
    return fig


def plotly_prato_forca_deflexao(calc: CalculadoraMolaPrato) -> go.Figure:
    res = calc.calcular()
    inp = calc.inp
    E = inp.material.young_modulus(inp.temp_c)

    s_prato_vals = np.linspace(0.0, inp.h0, 180)
    f_prato_vals = np.array([calc.forca_em_deflexao(float(s), E) for s in s_prato_vals])
    s_conj_vals = s_prato_vals * inp.empilhamento_serie
    f_conj_vals = f_prato_vals * inp.empilhamento_paralelo

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=s_conj_vals,
            y=f_conj_vals,
            mode="lines",
            name=f"Conjunto ({inp.empilhamento_serie}S × {inp.empilhamento_paralelo}P)",
            line=dict(color="#1f77b4", width=2.8),
            customdata=np.column_stack((s_prato_vals, f_prato_vals)),
            hovertemplate=(
                "<b>s conjunto:</b> %{x:.2f} mm (s/prato = %{customdata[0]:.2f} mm)<br>"
                "<b>F conjunto:</b> %{y:.1f} N (F/prato = %{customdata[1]:.1f} N)<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[res["s_conjunto_mm"]],
            y=[res["F_conjunto_N"]],
            mode="markers+text",
            name="Ponto de trabalho",
            text=[f"{res['F_conjunto_N']:.0f} N"],
            textposition="top left",
            marker=dict(color="#2ca02c", size=11, line=dict(color="white", width=1.5)),
        )
    )
    fig.update_layout(
        title=dict(text=f"Mola Prato (DIN 2092): Curva Não Linear — {res['projeto']}", x=0.0, xanchor="left"),
        xaxis_title="Deflexão total do conjunto s [mm]",
        yaxis_title="Força total do conjunto F [N]",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        margin=dict(l=55, r=20, t=55, b=90),
        height=420,
    )
    return fig
