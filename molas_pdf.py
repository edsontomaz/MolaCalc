from __future__ import annotations

import io
from datetime import datetime
from typing import Optional

import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from molas_desenho import desenhar_compressao
from molas_engine import CalculadoraMolaCompressao
from molas_plots import (
    plotar_diagrama_goodman,
    plotar_forca_deflexao,
    plotar_limite_flambagem,
    plotar_modulo_temperatura,
    plotar_relaxacao_termica,
)


def _fig_para_bytes_png(fig, dpi: int = 160) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _estilo_tabela(header_bg: str = "#1F3A5F") -> TableStyle:
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTSIZE", (0, 1), (-1, -1), 8.2),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6F9")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])


def gerar_ficha_tecnica_pdf(
    calc: CalculadoraMolaCompressao,
    caminho_saida: Optional[str] = None,
    cliente: str = "",
    codigo_desenho: str = "",
    acabamento: str = "Oleada / conforme acordo",
) -> bytes:
    """
    Gera uma ficha técnica em PDF (A4) pronta para cotação/desenho.
    Se `caminho_saida` for informado, grava o arquivo em disco além de retornar os bytes.
    """
    res = calc.calcular()
    g = res["geometria"]
    c = res["constantes"]
    tol = res["tolerancias_DIN2095"]
    fl = res["flambagem"]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Ficha Técnica — {res['projeto']}",
    )

    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        "TituloFicha",
        parent=styles["Heading1"],
        fontSize=14,
        textColor=colors.HexColor("#1F3A5F"),
        spaceAfter=4,
    )
    subtitulo_style = ParagraphStyle(
        "SubtituloFicha",
        parent=styles["Heading2"],
        fontSize=10,
        textColor=colors.HexColor("#1F3A5F"),
        spaceBefore=8,
        spaceAfter=4,
    )
    texto_style = ParagraphStyle(
        "TextoFicha",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
    )

    elementos = []

    # Cabeçalho
    data_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    elementos.append(Paragraph("FICHA TÉCNICA — MOLA HELICOIDAL DE COMPRESSÃO", titulo_style))
    elementos.append(
        Paragraph(
            f"<b>Projeto:</b> {res['projeto']} &nbsp;|&nbsp; "
            f"<b>Normas:</b> EN 13906-1:2013 / DIN 2095 &nbsp;|&nbsp; "
            f"<b>Emissão:</b> {data_str}",
            texto_style,
        )
    )
    if cliente or codigo_desenho:
        elementos.append(
            Paragraph(
                f"<b>Cliente:</b> {cliente or '-'} &nbsp;|&nbsp; "
                f"<b>Desenho/Código:</b> {codigo_desenho or '-'} &nbsp;|&nbsp; "
                f"<b>Acabamento:</b> {acabamento}",
                texto_style,
            )
        )
    elementos.append(Spacer(1, 4 * mm))

    # Desenho técnico cotado (DIN 2095 Fig. 1 / Fig. 2)
    buf_des = _fig_para_bytes_png(desenhar_compressao(calc), dpi=160)
    elementos.append(Image(buf_des, width=178 * mm, height=96 * mm))
    elementos.append(Spacer(1, 3 * mm))

    # 1. Material e Geometria
    elementos.append(Paragraph("1. Dados de Material, Operação e Geometria", subtitulo_style))
    tab_geom = Table(
        [
            ["Parâmetro", "Valor", "Parâmetro", "Valor"],
            ["Material", res["material"], "Temperatura de operação", f"{res['temperatura_C']} °C"],
            ["Diâmetro do fio (d)", f"{g['d_mm']} mm", "Módulo G(T)", f"{c['G_MPa']} MPa"],
            ["Diâmetro médio (Dm)", f"{g['D_mm']} mm", "Módulo E(T)", f"{c['E_MPa']} MPa"],
            ["Diâmetro externo (De)", f"{g['De_mm']} mm", "Taxa de mola (R)", f"{c['R_N_mm']} N/mm"],
            ["Diâmetro interno (Di)", f"{g['Di_mm']} mm", "Índice da mola (w = D/d)", f"{g['w']}"],
            ["Espiras ativas (n)", f"{g['n']}", "Espiras totais (nt)", f"{g['nt']}"],
            ["Comprimento livre (L0)", f"{g['L0_mm']} mm", "Comprimento sólido (Lc)", f"{g['Lc_mm']} mm"],
            ["Folga mínima (Sa)", f"{g['Sa_mm']} mm", "Comprimento mínimo (Ln)", f"{g['Ln_mm']} mm"],
            ["ΔDe em bloco", f"{g['delta_De_mm']} mm", "Massa estimada", f"{res['massa_kg']:.4f} kg"],
            ["Fator k (Bergsträsser)", f"{c['k_bergstrasser']}", "Fator k (Wahl)", f"{c['k_wahl']}"],
        ],
        colWidths=[46 * mm, 45 * mm, 46 * mm, 45 * mm],
    )
    tab_geom.setStyle(_estilo_tabela())
    elementos.append(tab_geom)

    # 2. Pontos de operação
    elementos.append(Paragraph("2. Pontos de Operação e Tensões", subtitulo_style))
    linhas_pts = [["Ponto", "Deflexão s [mm]", "Altura L [mm]", "Força F [N]", "τ nominal [MPa]", "τk corrigida [MPa]", "Energia W [N·mm]"]]
    for nome, p in res["pontos"].items():
        linhas_pts.append([
            nome,
            f"{p['s_mm']:.2f}",
            f"{p['L_mm']:.2f}",
            f"{p['F_N']:.2f}",
            f"{p['tau_MPa']:.2f}",
            f"{p['tau_k_MPa']:.2f}",
            f"{p['W_Nmm']:.2f}",
        ])
    tab_pts = Table(linhas_pts, colWidths=[18 * mm, 26 * mm, 25 * mm, 25 * mm, 28 * mm, 30 * mm, 30 * mm])
    tab_pts.setStyle(_estilo_tabela())
    elementos.append(tab_pts)

    # 3. Tabela de Tolerâncias DIN 2095 e Flambagem
    elementos.append(Paragraph("3. Tolerâncias DIN 2095 e Verificação de Estabilidade", subtitulo_style))
    sk_texto = f"{fl['sK_mm']:.2f} mm" if fl["sK_mm"] is not None else "Incondicionalmente estável"
    linhas_tol = [
        ["Critério", "Especificação / Valor", "Observação para Cotação / Inspeção"],
        ["Fator de grau (Q)", f"{tol['Q']}", f"Grau {calc.inp.grau_din2095.value} (DIN 2095)"],
        ["Tolerância comprimento (A_L0)", f"± {tol['A_L0_mm']:.2f} mm", f"k_f = {tol['k_f']} | a_F = {tol['a_F']}"],
        ["Tolerância força F1 (A_F1)", f"± {tol['A_F1_N']:.2f} N", "EN 15800 Anexo A"],
        ["Tolerância força F2 (A_F2)", f"± {tol['A_F2_N']:.2f} N", "EN 15800 Anexo A"],
        ["Tolerância força Fn (A_Fn)", f"± {tol['A_Fn_N']:.2f} N", "EN 15800 Anexo A"],
        ["Perpendicularidade (e1 máx.)", f"{tol['e1_max_mm']:.2f} mm", "Desvio angular da face em relação à geratriz"],
        ["Paralelismo (e2 máx.)", f"{tol['e2_max_mm']:.2f} mm", "Desvio entre faces extremas retificadas"],
        ["Tensão admissível (τ adm)", f"{res['tau_adm_MPa']} MPa", "Referência de projeto para o regime selecionado"],
        ["Flambagem (ν·L0/D)", f"{fl['lambda_nu']} (ν = {fl['nu']})", f"sK = {sk_texto} | Estável: {'Sim' if fl['estavel'] else 'Não'}"],
        ["Frequência natural (fe)", f"{res['frequencia_natural_Hz']:.2f} Hz", "1ª ordem — EN 13906-1 Eq. (20)"],
        ["Relaxação estimada (48 h)", ("Dados insuficientes" if res["relaxacao_48h"]["estimativa_fora_faixa"] else f"≈ {res['relaxacao_48h']['relaxacao_48h_pct']:.2f} %"), ("Sem curva aplicável" if res["relaxacao_48h"]["estimativa_fora_faixa"] else res["relaxacao_48h"]["fonte"])],
        ["Tolerância diâmetro (A_D)", f"± {tol['A_D_mm']:.2f} mm" if tol.get("A_D_mm") is not None else "fora faixa (0,63–200 mm)", "EN 15800 Tabela 3"],
        ["Pressão de retífica (R/d)", f"{res['retifica_EN15800']['R_sobre_d_N_mm2']:.4f} N/mm²", res["retifica_EN15800"]["status"]],
        ["De / Di / L0 na temp.", f"{res['dilatacao_termica']['De_T_mm']:.2f} / {res['dilatacao_termica']['Di_T_mm']:.2f} / {res['dilatacao_termica']['L0_T_mm']:.2f} mm", f"ΔT = {res['dilatacao_termica']['delta_T_C']:.1f} °C"],
        ["Tensão de impacto (τSt)", f"{res['tensao_impacto_MPa']:.2f} MPa", f"vSt = {calc.inp.velocidade_impacto_m_s:.2f} m/s"],
        ["Acabamento / Fadiga", "Jateada (ISO 26910-1)" if calc.inp.shot_peened else "Não jateada", f"Limite N ≥ {res['N_limite_vida_infinita']:.0e}"],
    ]
    if res.get("carga_transversal"):
        tr = res["carga_transversal"]
        linhas_tol.append([
            "Carga transversal (FQ / sQ)",
            f"{tr['FQ_N']:.1f} N / {tr['sQ_mm']:.2f} mm",
            f"RQ = {tr['RQ_N_mm']:.2f} N/mm | τmax = {tr['tau_max_MPa']:.1f} MPa",
        ])
    tab_tol = Table(linhas_tol, colWidths=[48 * mm, 48 * mm, 86 * mm])
    tab_tol.setStyle(_estilo_tabela("#2E5B4E"))
    elementos.append(tab_tol)

    # 4. Status / Alertas
    elementos.append(Paragraph("4. Parecer de Verificação", subtitulo_style))
    if res["alertas"]:
        for a in res["alertas"]:
            elementos.append(Paragraph(f"• <b>[ALERTA]</b> {a}", texto_style))
    else:
        elementos.append(
            Paragraph(
                "• Nenhum limite implementado foi excedido; o projeto requer validação técnica.",
                texto_style,
            )
        )

    for aviso in res["avisos"]:
        elementos.append(Paragraph(f"• <b>[VALIDAÇÃO PENDENTE]</b> {aviso}", texto_style))

    # 5. Gráficos embutidos
    elementos.append(Paragraph("5. Gráficos de Desempenho", subtitulo_style))
    buf_fs = _fig_para_bytes_png(plotar_forca_deflexao(calc))
    buf_gt = _fig_para_bytes_png(plotar_modulo_temperatura(calc))
    buf_fl = _fig_para_bytes_png(plotar_limite_flambagem(calc))

    img_fs = Image(buf_fs, width=88 * mm, height=54 * mm)
    img_gt = Image(buf_gt, width=88 * mm, height=54 * mm)
    tab_graf_1 = Table([[img_fs, img_gt]], colWidths=[91 * mm, 91 * mm])
    tab_graf_1.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elementos.append(tab_graf_1)
    elementos.append(Spacer(1, 2 * mm))

    img_fl = Image(buf_fl, width=102 * mm, height=62 * mm)
    tab_graf_2 = Table([[img_fl]], colWidths=[182 * mm])
    tab_graf_2.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elementos.append(tab_graf_2)

    buf_gm = _fig_para_bytes_png(plotar_diagrama_goodman(calc))
    buf_rx = _fig_para_bytes_png(plotar_relaxacao_termica(calc))
    tab_graf_3 = Table(
        [[Image(buf_gm, width=88 * mm, height=56 * mm), Image(buf_rx, width=88 * mm, height=56 * mm)]],
        colWidths=[91 * mm, 91 * mm],
    )
    tab_graf_3.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elementos.append(Spacer(1, 2 * mm))
    elementos.append(tab_graf_3)

    doc.build(elementos)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    if caminho_saida:
        with open(caminho_saida, "wb") as f:
            f.write(pdf_bytes)

    return pdf_bytes


from molas_desenho import desenhar_prato, desenhar_torcao, desenhar_tracao
from molas_engine import CalculadoraMolaPrato, CalculadoraMolaTorcao, CalculadoraMolaTracao
from molas_plots import (
    plotar_prato_forca_deflexao,
    plotar_torcao_momento_angulo,
    plotar_tracao_forca_curso,
)


def _montar_pdf_generico(
    titulo: str,
    normas: str,
    projeto: str,
    linhas_tabela: list,
    alertas: list,
    fig_desenho,
    fig_curva,
    caminho_saida: Optional[str] = None,
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
        title=f"Ficha Técnica — {projeto}",
    )
    styles = getSampleStyleSheet()
    t_style = ParagraphStyle("TF", parent=styles["Heading1"], fontSize=14, textColor=colors.HexColor("#1F3A5F"), spaceAfter=4)
    s_style = ParagraphStyle("SF", parent=styles["Heading2"], fontSize=10, textColor=colors.HexColor("#1F3A5F"), spaceBefore=8, spaceAfter=4)
    n_style = ParagraphStyle("NF", parent=styles["Normal"], fontSize=8.5, leading=11)

    elems = [
        Paragraph(titulo, t_style),
        Paragraph(
            f"<b>Projeto:</b> {projeto} &nbsp;|&nbsp; <b>Normas:</b> {normas} &nbsp;|&nbsp; "
            f"<b>Emissão:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            n_style,
        ),
        Spacer(1, 3 * mm),
        Paragraph("1. Desenho Técnico Esquemático", s_style),
        Image(_fig_para_bytes_png(fig_desenho), width=176 * mm, height=74 * mm),
        Paragraph("2. Parâmetros e Resultados de Cálculo", s_style),
    ]
    tab = Table(linhas_tabela, colWidths=[46 * mm, 45 * mm, 46 * mm, 45 * mm])
    tab.setStyle(_estilo_tabela())
    elems.append(tab)

    elems.append(Paragraph("3. Parecer de Verificação", s_style))
    if alertas:
        for a in alertas:
            elems.append(Paragraph(f"• <b>[ALERTA]</b> {a}", n_style))
    else:
        elems.append(Paragraph("• Nenhum limite implementado foi excedido; o projeto requer validação técnica.", n_style))

    elems.append(Paragraph("4. Curva de Desempenho", s_style))
    elems.append(Image(_fig_para_bytes_png(fig_curva), width=140 * mm, height=82 * mm))

    doc.build(elems)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    if caminho_saida:
        with open(caminho_saida, "wb") as f:
            f.write(pdf_bytes)
    return pdf_bytes


def gerar_ficha_tecnica_tracao_pdf(calc: CalculadoraMolaTracao, caminho_saida: Optional[str] = None) -> bytes:
    r, i = calc.calcular(), calc.inp
    linhas = [
        ["Parâmetro", "Valor", "Parâmetro", "Valor"],
        ["Material", r["material"], "Temperatura", f"{r['temperatura_C']} °C"],
        ["Fio (d)", f"{i.d} mm", "Diâmetro médio (Dm)", f"{i.D} mm"],
        ["Espiras ativas (n)", f"{i.n}", "Índice (w = D/d)", f"{r['w']}"],
        ["Módulo G(T)", f"{r['G_MPa']} MPa", "Taxa de mola (R)", f"{r['R_N_mm']} N/mm"],
        ["Comprimento L0", f"{i.L0} mm", "Comprimento Lmax", f"{r['L_max_mm']} mm"],
        ["Pré-tensão (F0)", f"{r['F0_N']} N", "Força máxima (Fmax)", f"{r['F_max_N']} N"],
        ["τ máxima", f"{r['tau_max_MPa']} MPa", "τk corrigida", f"{r['tau_k_max_MPa']} MPa"],
        ["σ flexão no gancho", f"{r['sigma_gancho_MPa']} MPa", "Curso de trabalho", f"{i.s_trabalho} mm"],
    ]
    return _montar_pdf_generico(
        "FICHA TÉCNICA — MOLA HELICOIDAL DE TRAÇÃO", "EN 13906-2 / DIN 2097",
        r["projeto"], linhas, r["alertas"], desenhar_tracao(calc), plotar_tracao_forca_curso(calc), caminho_saida,
    )


def gerar_ficha_tecnica_torcao_pdf(calc: CalculadoraMolaTorcao, caminho_saida: Optional[str] = None) -> bytes:
    r, i = calc.calcular(), calc.inp
    linhas = [
        ["Parâmetro", "Valor", "Parâmetro", "Valor"],
        ["Material", r["material"], "Temperatura", f"{r['temperatura_C']} °C"],
        ["Fio (d)", f"{i.d} mm", "Diâmetro médio (Dm)", f"{i.D} mm"],
        ["Espiras ativas (n)", f"{i.n}", "Índice (w = D/d)", f"{r['w']}"],
        ["Módulo E(T)", f"{r['E_MPa']} MPa", "Taxa angular (R)", f"{r['R_Nmm_grau']} N·mm/°"],
        ["Ângulo (α)", f"{i.angulo_graus}°", "Braço de alavanca", f"{i.braco_mm} mm"],
        ["Momento (M)", f"{r['momento_Nmm']} N·mm", "Força no braço", f"{r['forca_braco_N']} N"],
        ["σ nominal", f"{r['sigma_nom_MPa']} MPa", "σ máx. (k_i)", f"{r['sigma_max_MPa']} MPa"],
    ]
    return _montar_pdf_generico(
        "FICHA TÉCNICA — MOLA HELICOIDAL DE TORÇÃO", "EN 13906-3 / DIN 2088",
        r["projeto"], linhas, r["alertas"], desenhar_torcao(calc), plotar_torcao_momento_angulo(calc), caminho_saida,
    )


def gerar_ficha_tecnica_prato_pdf(calc: CalculadoraMolaPrato, caminho_saida: Optional[str] = None) -> bytes:
    r, i = calc.calcular(), calc.inp
    linhas = [
        ["Parâmetro", "Valor", "Parâmetro", "Valor"],
        ["Material", r["material"], "Temperatura", f"{r['temperatura_C']} °C"],
        ["Diâmetro externo (De)", f"{i.De} mm", "Diâmetro interno (Di)", f"{i.Di} mm"],
        ["Espessura (t)", f"{i.t} mm", "Altura interna (h0)", f"{i.h0} mm"],
        ["Relação h0/t", f"{r.get('razao_h0_t', round(i.h0 / i.t, 3))}", "Empilhamento", f"{i.empilhamento_serie}S × {i.empilhamento_paralelo}P"],
        ["Módulo E(T)", f"{r['E_MPa']} MPa", "Deflexão conjunto", f"{r['s_conjunto_mm']} mm"],
        ["Força por prato", f"{r['F_prato_N']} N", "Força do conjunto", f"{r['F_conjunto_N']} N"],
        ["σ bordo superior", f"{r['sigma_superior_MPa']} MPa", "σ bordo inferior", f"{r['sigma_inferior_MPa']} MPa"],
    ]
    return _montar_pdf_generico(
        "FICHA TÉCNICA — MOLA PRATO (BELLEVILLE)", "DIN 2092 / DIN 2093 / EN 16983",
        r["projeto"], linhas, r["alertas"], desenhar_prato(calc), plotar_prato_forca_deflexao(calc), caminho_saida,
    )
