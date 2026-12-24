from __future__ import annotations

import math
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np

from molas_engine import (
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
    TipoExtremidade,
)


def _cota_vertical(ax, x, y0, y1, texto, dx_texto=0.0, ha="left", fontsize=8):
    ax.annotate(
        "", xy=(x, y0), xytext=(x, y1),
        arrowprops=dict(arrowstyle="<->", color="#1F3A5F", lw=1.0),
    )
    ax.plot([x - 1.2, x + 1.2], [y0, y0], color="#1F3A5F", lw=0.7)
    ax.plot([x - 1.2, x + 1.2], [y1, y1], color="#1F3A5F", lw=0.7)
    ax.text(x + dx_texto, 0.5 * (y0 + y1), texto, va="center", ha=ha, fontsize=fontsize, color="#111111")


def _cota_horizontal(ax, y, x0, x1, texto, dy_texto=0.0, va="bottom", fontsize=8):
    ax.annotate(
        "", xy=(x0, y), xytext=(x1, y),
        arrowprops=dict(arrowstyle="<->", color="#1F3A5F", lw=1.0),
    )
    ax.plot([x0, x0], [y - 1.2, y + 1.2], color="#1F3A5F", lw=0.7)
    ax.plot([x1, x1], [y - 1.2, y + 1.2], color="#1F3A5F", lw=0.7)
    ax.text(0.5 * (x0 + x1), y + dy_texto, texto, va=va, ha="center", fontsize=fontsize, color="#111111")


# ---------------------------------------------------------------------------
# 1. COMPRESSÃO (DIN 2095 Fig. 1 / Fig. 2)
# ---------------------------------------------------------------------------
def desenhar_compressao(calc: CalculadoraMolaCompressao) -> Figure:
    res = calc.calcular()
    g = res["geometria"]
    tol = res["tolerancias_DIN2095"]
    p2 = res["pontos"]["P2"]
    pn = res["pontos"]["Pn"]
    retificada = calc.inp.extremidade == TipoExtremidade.FECHADA_RETIFICADA

    fig = plt.figure(figsize=(10.0, 5.4))
    ax = fig.add_axes([0.04, 0.06, 0.64, 0.84])
    ax_plan = fig.add_axes([0.69, 0.14, 0.28, 0.68])

    # Geometria normalizada para o desenho (proporcional à mola real)
    Dm = g["D_mm"]
    d = g["d_mm"]
    De = g["De_mm"]
    Di = g["Di_mm"]
    L0 = g["L0_mm"]
    L2 = p2["L_mm"]
    Ln = g["Ln_mm"]
    Lc = g["Lc_mm"]
    n_vis = max(4, min(int(round(g["n"])), 12))

    # Escala horizontal do diagrama
    x_centro = 0.0
    r_m = Dm / 2.0
    r_e = De / 2.0
    r_i = Di / 2.0

    # Corpo helicoidal esquemático (estilo Fig. 1 DIN 2095)
    t = np.linspace(0, n_vis * 2 * math.pi, 500)
    x_h = r_m * np.cos(t)
    y_h = (L0 - d) * (t / (n_vis * 2 * math.pi)) + d / 2.0
    ax.plot(x_h, y_h, color="#111111", lw=1.6, zorder=2)

    # Círculos de seção do fio nas extremidades/laterais
    passo_vis = (L0 - d) / n_vis
    for k in range(n_vis + 1):
        yc = d / 2.0 + k * passo_vis
        if k % 2 == 0:
            ax.add_patch(patches.Circle((r_m, yc), d / 2.0, facecolor="#CBD5E1", edgecolor="#111111", lw=0.9, zorder=3))
        else:
            ax.add_patch(patches.Circle((-r_m, yc), d / 2.0, facecolor="#CBD5E1", edgecolor="#111111", lw=0.9, zorder=3))

    # Linhas de apoio retificadas no topo e na base
    if retificada:
        ax.plot([-r_e * 1.15, r_e * 1.15], [0, 0], color="#111111", lw=1.8)
        ax.plot([-r_e * 1.15, r_e * 1.15], [L0, L0], color="#111111", lw=1.8)

    # Eixo de simetria
    ax.plot([x_centro, x_centro], [-0.08 * L0, 1.08 * L0], color="#64748B", ls="-.", lw=0.9)

    # Cotas de diâmetro (De / Da, Dm, Di) e fio d
    y_da = -0.09 * L0
    y_dm = -0.18 * L0
    y_di = -0.27 * L0
    _cota_horizontal(ax, y_da, -r_e, r_e, f"De (Da) = {De:.2f} mm", dy_texto=-0.01 * L0, va="top")
    _cota_horizontal(ax, y_dm, -r_m, r_m, f"Dm = {Dm:.2f} mm", dy_texto=-0.01 * L0, va="top")
    _cota_horizontal(ax, y_di, -r_i, r_i, f"Di = {Di:.2f} mm", dy_texto=-0.01 * L0, va="top")

    # Cota do fio d
    ax.annotate(
        f"Ød = {d:.2f} mm",
        xy=(r_m + d / 2.0, d / 2.0),
        xytext=(r_e * 1.25, d / 2.0),
        arrowprops=dict(arrowstyle="->", color="#1F3A5F", lw=0.9),
        va="center", fontsize=8,
    )

    # Cotas DIN 2095 e1 / e2 (quando retificada)
    if retificada:
        ax.text(
            -r_e * 1.22, L0 * 0.96,
            f"e1 ≤ {tol['e1_max_mm']:.2f} mm\ne2 ≤ {tol['e2_max_mm']:.2f} mm",
            ha="right", va="top", fontsize=7.8,
            bbox=dict(boxstyle="round,pad=0.25", fc="#F1F5F9", ec="#94A3B8", lw=0.7),
        )

    # Diagrama triangular teórico F x L ao lado (igual Fig. 1 DIN 2095)
    x_tri = r_e * 1.55
    larg_tri = max(r_e * 1.35, Dm * 0.9)
    F_bl = max(res["pontos"]["Pbl"]["F_N"], 1.0)
    escala_f = larg_tri / F_bl

    x_f2 = x_tri + p2["F_N"] * escala_f
    x_fn = x_tri + pn["F_N"] * escala_f
    x_fbl = x_tri + F_bl * escala_f

    # Triângulo
    ax.plot([x_tri, x_tri], [0, L0], color="#111111", lw=1.2)
    ax.plot([x_tri, x_fbl], [L0, Lc], color="#1F77B4", lw=1.8)
    ax.plot([x_tri, x_fbl], [Lc, Lc], color="#111111", ls="--", lw=1.0)

    # Setas de força F2 e Fn
    ax.annotate("", xy=(x_f2, L2), xytext=(x_tri, L2), arrowprops=dict(arrowstyle="->", color="#2CA02C", lw=1.3))
    ax.text(0.5 * (x_tri + x_f2), L2 + 0.015 * L0, f"F2 = {p2['F_N']:.0f} N", ha="center", va="bottom", fontsize=7.6, color="#1B5E20")

    ax.annotate("", xy=(x_fn, Ln), xytext=(x_tri, Ln), arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.3))
    ax.text(0.5 * (x_tri + x_fn), Ln - 0.015 * L0, f"Fn = {pn['F_N']:.0f} N", ha="center", va="top", fontsize=7.6, color="#92400E")

    # Cotas verticais L0, L2, Ln, Lc e Sa
    x_c1 = x_fbl + r_e * 0.25
    x_c2 = x_c1 + r_e * 0.55
    x_c3 = x_c2 + r_e * 0.55
    _cota_vertical(ax, x_c1, 0, Lc, f"Lc={Lc:.1f}", dx_texto=0.06 * r_e, fontsize=7.4)
    _cota_vertical(ax, x_c1, Lc, Ln, f"Sa={g['Sa_mm']:.1f}", dx_texto=0.06 * r_e, fontsize=7.2)
    _cota_vertical(ax, x_c2, 0, Ln, f"Ln={Ln:.1f}", dx_texto=0.06 * r_e, fontsize=7.4)
    _cota_vertical(ax, x_c2, 0, L2, "", dx_texto=0.0)
    ax.text(x_c2 + 0.06 * r_e, L2, f"L2={L2:.1f}", va="bottom", ha="left", fontsize=7.2, color="#1B5E20")
    _cota_vertical(ax, x_c3, 0, L0, f"L0={L0:.1f}", dx_texto=0.06 * r_e, fontsize=7.8)

    titulo_fim = "Extremidades fechadas e retificadas (DIN 2095 Fig. 1)" if retificada else "Extremidades fechadas sem retífica (DIN 2095 Fig. 2)"
    ax.set_title(f"{res['projeto']} — {titulo_fim}", fontsize=10.5, pad=10, color="#1F3A5F", fontweight="bold")
    ax.set_xlim(-r_e * 1.95, x_c3 + r_e * 1.25)
    ax.set_ylim(-0.34 * L0, 1.12 * L0)
    ax.axis("off")

    # Vista de topo (apoio 270° +60°/-0° da Fig. 1 DIN 2095)
    ax_plan.set_aspect("equal")
    circ_ext = patches.Circle((0, 0), r_e, fill=False, edgecolor="#111111", lw=1.4)
    circ_int = patches.Circle((0, 0), r_i, fill=False, edgecolor="#111111", lw=1.4)
    ax_plan.add_patch(circ_ext)
    ax_plan.add_patch(circ_int)
    if retificada:
        arco = patches.Arc((0, 0), 2 * r_m, 2 * r_m, theta1=0, theta2=270, color="#1F77B4", lw=3.0)
        ax_plan.add_patch(arco)
        ax_plan.text(0, -r_e * 1.28, "Apoio retificado\n270° (+60° / −0°)", ha="center", va="top", fontsize=7.8, color="#1F3A5F")
    else:
        ax_plan.text(0, -r_e * 1.28, "Espira terminal\nsem retífica", ha="center", va="top", fontsize=7.8, color="#475569")
    ax_plan.text(0, r_e * 1.22, f"n = {g['n']} | nt = {g['nt']}\nw = {g['w']}", ha="center", va="bottom", fontsize=7.8)
    ax_plan.set_xlim(-r_e * 1.6, r_e * 1.6)
    ax_plan.set_ylim(-r_e * 1.75, r_e * 1.65)
    ax_plan.set_title("Vista de topo", fontsize=9.2, color="#1F3A5F")
    ax_plan.axis("off")

    return fig


# ---------------------------------------------------------------------------
# 2. TRAÇÃO (EN 13906-2 / DIN 2097)
# ---------------------------------------------------------------------------
def desenhar_tracao(calc: CalculadoraMolaTracao) -> Figure:
    res = calc.calcular()
    inp = calc.inp
    d, D, L0 = inp.d, inp.D, inp.L0
    De, Di = D + d, D - d
    Lk = inp.n * d + d  # corpo fechado aproximado
    Lh = max(0.5 * (L0 - Lk), 0.5 * Di)

    fig, ax = plt.subplots(figsize=(9.2, 3.8))
    ax.set_aspect("equal")

    # Corpo fechado de espiras (horizontal)
    x0 = -Lk / 2.0
    n_vis = max(6, min(int(round(inp.n)), 18))
    t = np.linspace(0, n_vis * 2 * math.pi, 400)
    x_h = x0 + Lk * (t / (n_vis * 2 * math.pi))
    y_h = (D / 2.0) * np.sin(t)
    ax.plot(x_h, y_h, color="#111111", lw=1.6)

    # Ganchos alemães nas extremidades
    r_g = max(Di / 2.0, Lh / 2.0)
    g_esq = patches.Arc((x0 - r_g, 0), 2 * r_g, 2 * r_g, theta1=35, theta2=325, color="#111111", lw=1.8)
    g_dir = patches.Arc((-x0 + r_g, 0), 2 * r_g, 2 * r_g, theta1=-145, theta2=145, color="#111111", lw=1.8)
    ax.add_patch(g_esq)
    ax.add_patch(g_dir)

    # Setas de força F0 / Fmax
    ax.annotate("", xy=(x0 - 2.6 * r_g, 0), xytext=(x0 - 1.2 * r_g, 0), arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.8))
    ax.annotate("", xy=(-x0 + 2.6 * r_g, 0), xytext=(-x0 + 1.2 * r_g, 0), arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.8))
    ax.text(-x0 + 2.7 * r_g, 0, f"F0 = {res['F0_N']:.0f} N\nFmax = {res['F_max_N']:.0f} N", va="center", ha="left", fontsize=8)

    # Cotas principais (EN 13906-2 / DIN 2097)
    _cota_horizontal(ax, -De * 0.85, x0, -x0, f"Lk ≈ {Lk:.1f} mm", dy_texto=-0.08 * De, va="top")
    _cota_horizontal(ax, De * 0.85, x0 - 2 * r_g, -x0 + 2 * r_g, f"L0 = {L0:.1f} mm  (Lmax = {res['L_max_mm']:.1f} mm)", dy_texto=0.08 * De, va="bottom")
    _cota_vertical(ax, 0.0, -De / 2.0, De / 2.0, f"De = {De:.1f}\nDi = {Di:.1f}", dx_texto=0.06 * Lk, fontsize=7.6)

    ax.set_title(f"Mola de Tração (EN 13906-2 / DIN 2097) — Ød = {d:.2f} mm | n = {inp.n} | w = {res['w']}", fontsize=10, color="#1F3A5F", fontweight="bold")
    ax.set_xlim(x0 - 4.2 * r_g, -x0 + 5.0 * r_g)
    ax.set_ylim(-De * 1.45, De * 1.45)
    ax.axis("off")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# 3. TORÇÃO (EN 13906-3 / DIN 2088)
# ---------------------------------------------------------------------------
def desenhar_torcao(calc: CalculadoraMolaTorcao) -> Figure:
    res = calc.calcular()
    inp = calc.inp
    d, D, n, ang = inp.d, inp.D, inp.n, inp.angulo_graus
    De, Di = D + d, D - d
    Lk = (n + 1.5) * d
    Lkn = (n + 1.5 + ang / 360.0) * d
    Din = (D * n) / (n + ang / 360.0) - d

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 3.8))

    # Vista lateral do corpo
    n_vis = max(5, min(int(round(n)), 14))
    t = np.linspace(0, n_vis * 2 * math.pi, 350)
    x_h = -Lk / 2.0 + Lk * (t / (n_vis * 2 * math.pi))
    y_h = (D / 2.0) * np.sin(t)
    ax1.plot(x_h, y_h, color="#111111", lw=1.6)
    ax1.plot([-Lk / 2.0, -Lk / 2.0], [D / 2.0, D / 2.0 + inp.braco_mm * 0.45], color="#111111", lw=1.8)
    ax1.plot([Lk / 2.0, Lk / 2.0], [-D / 2.0, -D / 2.0 - inp.braco_mm * 0.45], color="#111111", lw=1.8)
    _cota_horizontal(ax1, -De * 0.9, -Lk / 2.0, Lk / 2.0, f"Lk = {Lk:.1f} mm\n(Lkn = {Lkn:.1f} mm)", dy_texto=-0.12 * De, va="top")
    ax1.text(0, De * 0.72, f"De = {De:.1f} mm | Di = {Di:.1f} mm\nDin(carga) = {Din:.2f} mm", ha="center", va="bottom", fontsize=7.8)
    ax1.set_title("Vista lateral (corpo e braços)", fontsize=9.5, color="#1F3A5F")
    ax1.set_aspect("equal")
    ax1.axis("off")

    # Vista axial com ângulo de deflexão α e momento M
    ax2.set_aspect("equal")
    ax2.add_patch(patches.Circle((0, 0), De / 2.0, fill=False, edgecolor="#111111", lw=1.4))
    ax2.add_patch(patches.Circle((0, 0), Di / 2.0, fill=False, edgecolor="#111111", lw=1.4))
    r_arm = De / 2.0 + max(inp.braco_mm * 0.45, De * 0.35)
    ax2.plot([0, r_arm], [0, 0], color="#111111", lw=2.0)
    rad = math.radians(ang)
    ax2.plot([0, r_arm * math.cos(rad)], [0, r_arm * math.sin(rad)], color="#1F77B4", lw=2.0)
    arco = patches.Arc((0, 0), 1.1 * De, 1.1 * De, theta1=0, theta2=ang, color="#D97706", lw=1.8)
    ax2.add_patch(arco)
    ax2.text(0.72 * De * math.cos(rad / 2.0), 0.72 * De * math.sin(rad / 2.0), f"α = {ang:.1f}°", fontsize=8.2, color="#92400E")
    ax2.text(0, -r_arm * 0.72, f"M = {res['momento_Nmm']:.1f} N·mm\nF(braço {inp.braco_mm:.0f} mm) = {res['forca_braco_N']:.1f} N", ha="center", va="top", fontsize=8)
    ax2.set_title("Vista axial (deflexão angular)", fontsize=9.5, color="#1F3A5F")
    ax2.set_xlim(-r_arm * 1.1, r_arm * 1.25)
    ax2.set_ylim(-r_arm * 1.15, r_arm * 1.15)
    ax2.axis("off")

    fig.suptitle(f"Mola de Torção (EN 13906-3 / DIN 2088) — Ød = {d:.2f} mm | n = {n} | σmax = {res['sigma_max_MPa']:.1f} MPa", fontsize=10, color="#1F3A5F", fontweight="bold")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# 4. MOLA PRATO / BELLEVILLE (DIN 2092 / DIN 2093)
# ---------------------------------------------------------------------------
def desenhar_prato(calc: CalculadoraMolaPrato) -> Figure:
    res = calc.calcular()
    inp = calc.inp
    De, Di, t, h0 = inp.De, inp.Di, inp.t, inp.h0
    l0 = t + h0
    re, ri = De / 2.0, Di / 2.0

    fig, ax = plt.subplots(figsize=(9.0, 3.8))
    ax.set_aspect("equal")

    # Perfil em corte (seção esquerda e direita do cone)
    poly_dir = patches.Polygon([(ri, l0 - t), (re, 0), (re, t), (ri, l0)], closed=True, facecolor="#CBD5E1", edgecolor="#111111", lw=1.4)
    poly_esq = patches.Polygon([(-ri, l0 - t), (-re, 0), (-re, t), (-ri, l0)], closed=True, facecolor="#CBD5E1", edgecolor="#111111", lw=1.4)
    ax.add_patch(poly_dir)
    ax.add_patch(poly_esq)

    # Eixo de simetria
    ax.plot([0, 0], [-l0 * 0.6, l0 * 1.9], color="#64748B", ls="-.", lw=0.9)

    # Setas de força F
    ax.annotate("", xy=(ri, l0 + 0.05 * l0), xytext=(ri, l0 * 1.75), arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.8))
    ax.annotate("", xy=(-ri, l0 + 0.05 * l0), xytext=(-ri, l0 * 1.75), arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.8))
    ax.text(0, l0 * 1.82, f"F(prato) = {res['F_prato_N']:.0f} N | F(conj.) = {res['F_conjunto_N']:.0f} N", ha="center", va="bottom", fontsize=8.2, color="#92400E")

    # Cotas De, Di, t, h0, l0
    _cota_horizontal(ax, -l0 * 0.45, -re, re, f"De = {De:.2f} mm", dy_texto=-0.08 * l0, va="top")
    _cota_horizontal(ax, l0 * 1.25, -ri, ri, f"Di = {Di:.2f} mm", dy_texto=0.06 * l0, va="bottom")
    _cota_vertical(ax, re + re * 0.14, 0, l0, f"l0 = {l0:.2f} mm", dx_texto=re * 0.04, fontsize=7.8)
    _cota_vertical(ax, -re - re * 0.14, 0, h0, f"h0 = {h0:.2f} mm", dx_texto=-re * 0.04, ha="right", fontsize=7.8)
    _cota_vertical(ax, re + re * 0.45, 0, t, f"t = {t:.2f} mm", dx_texto=re * 0.04, fontsize=7.8)

    # Info de empilhamento
    ax.text(
        0, -l0 * 1.05,
        f"Empilhamento: {inp.empilhamento_serie} em série × {inp.empilhamento_paralelo} em paralelo  |  "
        f"s(prato) = {inp.s:.2f} mm  |  s(conj.) = {res['s_conjunto_mm']:.2f} mm",
        ha="center", va="top", fontsize=8.0, color="#1F3A5F",
    )

    ax.set_title(f"Mola Prato / Belleville (DIN 2092 / DIN 2093) — {inp.material.nome}", fontsize=10, color="#1F3A5F", fontweight="bold")
    ax.set_xlim(-re * 1.65, re * 1.85)
    ax.set_ylim(-l0 * 1.5, l0 * 2.25)
    ax.axis("off")
    fig.tight_layout()
    return fig


def desenhar_referencia_extremidades(
    selecionada: TipoExtremidade = TipoExtremidade.FECHADA_RETIFICADA,
) -> Figure:
    """Comparativo visual entre Fig. 1 (retificada) e Fig. 2 (sem retífica) — DIN 2095 / EN 15800."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.8, 2.55))

    def _desenhar_mola_exemplo(ax, retificada: bool, ativa: bool):
        cor_borda = "#2563EB" if ativa else "#94A3B8"
        cor_fio = "#111827"
        lw_borda = 2.0 if ativa else 0.9

        xs_esq = [-1.0, -1.0, -1.0, -1.0]
        xs_dir = [1.0, 1.0, 1.0, 1.0]
        ys_esq = [0.55, 1.45, 2.35, 3.25] if not retificada else [0.35, 1.25, 2.15, 3.05]
        ys_dir = [0.15, 1.05, 1.95, 2.85] if not retificada else [0.35, 1.25, 2.15, 3.05]

        for k in range(3):
            ax.plot([xs_esq[k], xs_dir[k + 1]], [ys_esq[k], ys_dir[k + 1]], color=cor_fio, lw=1.4, zorder=1)
            ax.plot([xs_dir[k], xs_esq[k + 1]], [ys_dir[k], ys_esq[k + 1]], color="#475569", lw=1.1, ls="-", zorder=0)

        r_fio = 0.22
        for x, y in zip(xs_esq + xs_dir, ys_esq + ys_dir):
            ax.add_patch(
                patches.Circle((x, y), r_fio, facecolor="#CBD5E1", edgecolor=cor_fio, lw=0.9, zorder=3)
            )

        if retificada:
            ax.plot([-1.4, 1.4], [ys_esq[0] - 0.14, ys_esq[0] - 0.14], color=cor_fio, lw=1.8, zorder=4)
            ax.plot([-1.4, 1.4], [ys_esq[-1] + 0.14, ys_esq[-1] + 0.14], color=cor_fio, lw=1.8, zorder=4)
            ax.add_patch(patches.Rectangle((-1.4, ys_esq[-1] + 0.14), 2.8, 0.16, facecolor="#FFFFFF", edgecolor="none", zorder=3.5))
            ax.add_patch(patches.Rectangle((-1.4, ys_esq[0] - 0.30), 2.8, 0.16, facecolor="#FFFFFF", edgecolor="none", zorder=3.5))
            titulo = "Fig. 1 — Tipo 1\nFechada e retificada"
            formula = "Lc ≤ nt · dmax"
        else:
            titulo = "Fig. 2 — Tipo 2\nFechada sem retífica"
            formula = "Lc ≤ (nt + 1,5) · dmax"

        ax.set_title(
            titulo,
            fontsize=8.3,
            fontweight="bold" if ativa else "normal",
            color="#1D4ED8" if ativa else "#475569",
            pad=4,
        )
        ax.text(0.0, -0.35, formula, ha="center", va="top", fontsize=7.6, color="#1F2937")
        ax.set_xlim(-1.65, 1.65)
        ax.set_ylim(-0.78, 3.85)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_facecolor("#EFF6FF" if ativa else "#F8FAFC")
        for spine in ax.spines.values():
            spine.set_edgecolor(cor_borda)
            spine.set_linewidth(lw_borda)

    _desenhar_mola_exemplo(
        ax1, retificada=True, ativa=(selecionada == TipoExtremidade.FECHADA_RETIFICADA)
    )
    _desenhar_mola_exemplo(
        ax2, retificada=False, ativa=(selecionada == TipoExtremidade.FECHADA_NAO_RETIFICADA)
    )
    fig.tight_layout(pad=0.6)
    return fig
