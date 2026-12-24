from __future__ import annotations

import math
import numpy as np
import plotly.graph_objects as go

from molas_engine import CalculadoraMolaCompressao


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
        title=f"Curva Força × Deflexão — {res['projeto']}",
        xaxis_title="Deflexão s [mm]",
        yaxis_title="Força F [N]",
        hovermode="closest",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=50, r=20, t=65, b=45),
        height=380,
    )
    return fig


def plotly_modulo_temperatura(
    calc: CalculadoraMolaCompressao,
    t_min: float = 20.0,
    t_max: float = 550.0,
) -> go.Figure:
    mat = calc.inp.material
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
        title="Variação do Módulo de Cisalhamento G(T)",
        xaxis_title="Temperatura T [°C]",
        yaxis_title="Módulo G [MPa]",
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=50, r=20, t=65, b=45),
        height=380,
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
        title="Verificação de Flambagem (EN 13906-1)",
        xaxis_title="Esbeltez efetiva  ν · L₀ / D",
        yaxis_title="Deflexão relativa  s / L₀",
        xaxis=dict(range=[0.0, max(9.0, lam_op + 0.8)]),
        yaxis=dict(range=[0.0, 1.0]),
        hovermode="closest",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=50, r=20, t=65, b=45),
        height=390,
    )
    return fig
