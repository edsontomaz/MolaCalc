from __future__ import annotations

import math
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from molas_engine import (
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
)


def plotar_forca_deflexao(calc: CalculadoraMolaCompressao) -> Figure:
    res = calc.calcular()
    g = res["geometria"]
    R = res["constantes"]["R_N_mm"]
    sc = g["sc_mm"]
    sn = g["sn_mm"]
    s1 = res["pontos"]["P1"]["s_mm"]
    s2 = res["pontos"]["P2"]["s_mm"]

    s_vals = np.linspace(0.0, sc, 200)
    f_vals = R * s_vals

    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    ax.plot(s_vals, f_vals, color="#1f77b4", lw=2.2, label=f"R = {R:.2f} N/mm ({res['temperatura_C']} °C)")
    ax.axvline(sn, color="#ff7f0e", ls="--", lw=1.4, label=f"Limite seguro sn = {sn:.1f} mm")
    ax.axvline(sc, color="#d62728", ls=":", lw=1.4, label=f"Bloco sc = {sc:.1f} mm")

    ax.scatter([s1, s2], [R * s1, R * s2], color="#2ca02c", zorder=5, s=55)
    ax.annotate(f"P1 ({s1:.1f}, {R*s1:.0f} N)", (s1, R * s1), xytext=(6, -14), textcoords="offset points", fontsize=8)
    ax.annotate(f"P2 ({s2:.1f}, {R*s2:.0f} N)", (s2, R * s2), xytext=(6, -14), textcoords="offset points", fontsize=8)

    ax.set_title(f"Curva Força × Deflexão — {res['projeto']}")
    ax.set_xlabel("Deflexão s [mm]")
    ax.set_ylabel("Força F [N]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def plotar_modulo_temperatura(calc: CalculadoraMolaCompressao, t_min: float = 20.0, t_max: float = 550.0) -> Figure:
    mat = calc.inp.material
    if mat.curva_g_temp:
        t_min = max(t_min, min(t for t, _ in mat.curva_g_temp))
        t_max = min(t_max, max(t for t, _ in mat.curva_g_temp))
    temps = np.linspace(t_min, t_max, 120)
    g_vals = [mat.shear_modulus(float(t)) for t in temps]

    t_op = calc.inp.temp_c
    g_op = mat.shear_modulus(t_op)

    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    ax.plot(temps, g_vals, color="#9467bd", lw=2.2, label=f"G(T) — {mat.nome}")
    if not mat.curva_g_temp or t_min <= t_op <= t_max:
        ax.scatter([t_op], [g_op], color="#d62728", zorder=5, s=60, label=f"Operação: {t_op:.0f} °C ({g_op:.0f} MPa)")

    ax.set_title("Queda do Módulo de Cisalhamento G(T)")
    ax.set_xlabel("Temperatura T [°C]")
    ax.set_ylabel("Módulo G [MPa]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def plotar_limite_flambagem(calc: CalculadoraMolaCompressao) -> Figure:
    res = calc.calcular()
    G = res["constantes"]["G_MPa"]
    E = res["constantes"]["E_MPa"]
    rel = G / E

    # Curva limite EN 13906-1 Figura 6: sK/L0 vs (nu * L0 / D)
    lambdas = np.linspace(2.64, 9.0, 300)
    sk_l0 = []
    valid_l = []
    for lam in lambdas:
        termo = ((1.0 - rel) / (0.5 + rel)) * (math.pi / lam) ** 2
        if 1.0 - termo >= 0.0:
            val = (0.5 / (1.0 - rel)) * (1.0 - math.sqrt(1.0 - termo))
            if 0.0 <= val <= 1.0:
                valid_l.append(lam)
                sk_l0.append(val)

    lam_op = res["flambagem"]["lambda_nu"]
    s_l0_op = res["flambagem"]["s2_sobre_L0"]
    cor_pt = "#2ca02c" if res["flambagem"]["estavel"] else "#d62728"

    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    ax.plot(valid_l, sk_l0, color="#111111", lw=2.0, label="Limite teórico EN 13906-1")
    ax.fill_between(valid_l, sk_l0, 1.0, color="#d62728", alpha=0.10, label="Região de flambagem")
    ax.scatter([lam_op], [s_l0_op], color=cor_pt, s=75, zorder=5,
               label=f"Ponto atual ({lam_op:.2f}, {s_l0_op:.2f})")

    ax.set_xlim(0.0, max(9.0, lam_op + 0.8))
    ax.set_ylim(0.0, 1.0)
    ax.set_title("Verificação de Flambagem (EN 13906-1)")
    ax.set_xlabel("Esbeltez efetiva  ν · L₀ / D")
    ax.set_ylabel("Deflexão relativa  s / L₀")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def salvar_relatorio_png(calc: CalculadoraMolaCompressao, caminho: str = "relatorio_mola.png") -> str:
    """Exporta um painel único com os 3 gráficos em alta resolução."""
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    for ax, fn in zip(axes, (plotar_forca_deflexao, plotar_modulo_temperatura, plotar_limite_flambagem)):
        tmp = fn(calc)
        # Renderiza cada figura em imagem para manter formatação limpa no painel
        tmp.canvas.draw()
        img = np.asarray(tmp.canvas.buffer_rgba())
        ax.imshow(img)
        ax.axis("off")
        plt.close(tmp)
    fig.tight_layout()
    fig.savefig(caminho, dpi=180)
    plt.close(fig)
    return caminho


def plotar_diagrama_goodman(calc: CalculadoraMolaCompressao) -> Figure:
    res = calc.calcular()
    gm = res["goodman"]

    x_joelho = gm["tau_kU_joelho_MPa"]
    y0 = gm["tau_kO_0_MPa"]
    ymax = gm["tau_kO_max_MPa"]

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    # Envelope de vida infinita (entre diagonal τkO = τkU e limite superior)
    ax.fill(
        [0.0, x_joelho, ymax, 0.0],
        [y0, ymax, ymax, 0.0],
        color="#2ca02c", alpha=0.14, label="Envelope N = 10⁷ (ref. EN 13906-1)",
    )
    ax.plot([0.0, ymax], [0.0, ymax], color="#475569", ls="--", lw=1.2, label="τkO = τkU (estático)")
    ax.plot([0.0, x_joelho, ymax], [y0, ymax, ymax], color="#111111", lw=2.0, label="Limite τkO(10⁷)")

    cor_pt = "#2ca02c" if gm["aprovado_vida_infinita"] else "#d62728"
    ax.scatter([gm["tau_kU_MPa"]], [gm["tau_kO_MPa"]], color=cor_pt, s=75, zorder=5,
               label=f"Operação (τkU={gm['tau_kU_MPa']:.0f}, τkO={gm['tau_kO_MPa']:.0f} MPa)")

    ax.set_title(f"Goodman — estimativa não validada (d={calc.inp.d:.1f} mm)")
    ax.set_xlabel("Tensão mínima corrigida τkU [MPa]")
    ax.set_ylabel("Tensão máxima corrigida τkO [MPa]")
    ax.set_xlim(0, max(ymax * 1.1, gm["tau_kU_MPa"] * 1.15))
    ax.set_ylim(0, max(ymax * 1.12, gm["tau_kO_MPa"] * 1.15))
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.6)
    fig.tight_layout()
    return fig


def plotar_relaxacao_termica(calc: CalculadoraMolaCompressao) -> Figure:
    res = calc.calcular()
    tau_max = max(res["pontos"]["P2"]["tau_MPa"] * 1.25, 900.0)
    taus = np.linspace(200.0, tau_max, 120)

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    if res["relaxacao_48h"]["estimativa_fora_faixa"]:
        ax.text(0.5, 0.5, "Dados insuficientes para relaxação\nna condição de operação", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return fig
    for temp, cor in ((20.0, "#1f77b4"), (40.0, "#ff7f0e"), (80.0, "#d62728")):
        ys = [calc.estimar_relaxacao_48h_pct(float(t), temp)["relaxacao_48h_pct"] for t in taus]
        ax.plot(taus, ys, color=cor, lw=2.0, label=f"48 h — {int(temp)} °C")

    rx = res["relaxacao_48h"]
    ax.scatter([rx["tau_MPa"]], [rx["relaxacao_48h_pct"]], color="#111111", s=65, zorder=5,
               label=f"Ponto atual ≈ {rx['relaxacao_48h_pct']:.1f}%")

    ax.set_title("Relaxação Térmica Estimada (48 h — ref. EN 13906-1)")
    ax.set_xlabel("Tensão de cisalhamento inicial τ [MPa]")
    ax.set_ylabel("Perda de força ΔF / F [%]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.8)
    fig.tight_layout()
    return fig


def plotar_tracao_forca_curso(calc: CalculadoraMolaTracao) -> Figure:
    res = calc.calcular()
    inp = calc.inp
    s_vals = np.linspace(0.0, max(inp.s_trabalho * 1.15, 1.0), 150)
    f_vals = inp.F0 + res["R_N_mm"] * s_vals

    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(s_vals, f_vals, color="#1f77b4", lw=2.2, label=f"R = {res['R_N_mm']:.2f} N/mm")
    ax.scatter([0.0, inp.s_trabalho], [inp.F0, res["F_max_N"]], color="#2ca02c", s=55, zorder=5)
    ax.set_title(f"Tração: Força × Extensão — {res['projeto']}")
    ax.set_xlabel("Extensão s [mm]")
    ax.set_ylabel("Força F [N]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def plotar_torcao_momento_angulo(calc: CalculadoraMolaTorcao) -> Figure:
    res = calc.calcular()
    inp = calc.inp
    ang_vals = np.linspace(0.0, max(inp.angulo_graus * 1.2, 10.0), 150)
    m_vals = res["R_Nmm_grau"] * ang_vals

    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(ang_vals, m_vals, color="#9467bd", lw=2.2, label=f"R = {res['R_Nmm_grau']:.2f} N·mm/°")
    ax.scatter([inp.angulo_graus], [res["momento_Nmm"]], color="#d62728", s=55, zorder=5)
    ax.set_title(f"Torção: Momento × Ângulo — {res['projeto']}")
    ax.set_xlabel("Ângulo α [graus]")
    ax.set_ylabel("Momento M [N·mm]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def plotar_prato_forca_deflexao(calc: CalculadoraMolaPrato) -> Figure:
    res = calc.calcular()
    inp = calc.inp
    E = inp.material.young_modulus(inp.temp_c)
    s_p = np.linspace(0.0, inp.h0, 180)
    f_p = np.array([calc.forca_em_deflexao(float(s), E) for s in s_p])

    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(
        s_p * inp.empilhamento_serie,
        f_p * inp.empilhamento_paralelo,
        color="#1f77b4",
        lw=2.2,
        label=f"{inp.empilhamento_serie}S × {inp.empilhamento_paralelo}P",
    )
    ax.scatter([res["s_conjunto_mm"]], [res["F_conjunto_N"]], color="#2ca02c", s=55, zorder=5)
    ax.set_title(f"Mola Prato (DIN 2092) — {res['projeto']}")
    ax.set_xlabel("Deflexão do conjunto s [mm]")
    ax.set_ylabel("Força do conjunto F [N]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig
