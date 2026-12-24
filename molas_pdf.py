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

from molas_engine import CalculadoraMolaCompressao
from molas_plots import (
    plotar_forca_deflexao,
    plotar_limite_flambagem,
    plotar_modulo_temperatura,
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
    tab_tol = Table(
        [
            ["Critério", "Especificação / Valor", "Observação para Cotação / Inspeção"],
            ["Fator de qualidade (Q)", f"{tol['Q']}", f"Grau {calc.inp.grau_din2095.value} (DIN 2095)"],
            ["Perpendicularidade (e1 máx.)", f"{tol['e1_max_mm']:.2f} mm", "Desvio angular da face em relação à geratriz"],
            ["Paralelismo (e2 máx.)", f"{tol['e2_max_mm']:.2f} mm", "Desvio entre faces extremas retificadas"],
            ["Tensão admissível (τ adm)", f"{res['tau_adm_MPa']} MPa", "Referência de projeto para o regime selecionado"],
            ["Flambagem (ν·L0/D)", f"{fl['lambda_nu']} (ν = {fl['nu']})", f"sK = {sk_texto} | Estável: {'Sim' if fl['estavel'] else 'Não'}"],
        ],
        colWidths=[48 * mm, 48 * mm, 86 * mm],
    )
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
                "• <b>APROVADA:</b> todos os critérios verificados (índice w, espiras ativas, tensão nominal, curso seguro e flambagem) foram atendidos.",
                texto_style,
            )
        )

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

    doc.build(elementos)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    if caminho_saida:
        with open(caminho_saida, "wb") as f:
            f.write(pdf_bytes)

    return pdf_bytes
