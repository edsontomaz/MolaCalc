import io
import matplotlib.pyplot as plt
import streamlit as st

from molas_engine import (
    BANCO_MATERIAIS,
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
    CondicaoAssentamento,
    GrauQualidadeDIN2095,
    MolaCompressaoInput,
    MolaPratoInput,
    MolaTorcaoInput,
    MolaTracaoInput,
    RegimeCarga,
    TipoExtremidade,
    TipoFabricacao,
)
from molas_otimizador import otimizar_mola_compressao
from molas_pdf import gerar_ficha_tecnica_pdf
from molas_plots import plotar_forca_deflexao
from molas_plots_plotly import (
    plotly_forca_deflexao,
    plotly_limite_flambagem,
    plotly_modulo_temperatura,
)

st.set_page_config(page_title="Calculadora de Molas — Vapor & Óleo", layout="wide")
st.title("Calculadora de Molas para Vapor e Óleo")
st.caption("EN 13906-1 / DIN 2095 — Compressão, Tração, Torção, Prato e Otimização")

aba_comp, aba_outros, aba_otim = st.tabs([
    "Compressão + Gráficos",
    "Tração / Torção / Prato",
    "Otimização (SciPy)",
])

# ---------------------------------------------------------------------------
# ABA 1: COMPRESSÃO
# ---------------------------------------------------------------------------
with aba_comp:
    col_in, col_out = st.columns([1, 2])
    with col_in:
        nome_projeto = st.text_input("Nome / código do projeto", value="Nova Mola")
        regime_fluido = st.radio(
            "Ambiente de operação",
            ["Óleo (25–80 °C)", "Vapor (300–500 °C)", "Personalizado"],
            horizontal=True,
        )

        chaves_mat = list(BANCO_MATERIAIS.keys())
        if regime_fluido == "Óleo (25–80 °C)":
            mat_padrao, temp_padrao = "EN_10270_1_SH", 60.0
        elif regime_fluido == "Vapor (300–500 °C)":
            mat_padrao, temp_padrao = "NIMONIC_90", 400.0
        else:
            mat_padrao, temp_padrao = "EN_10270_1_SH", 20.0

        mat_sel = st.selectbox("Material", chaves_mat, index=chaves_mat.index(mat_padrao))
        temp_c = st.slider("Temperatura de operação [°C]", 20.0, 550.0, float(temp_padrao), step=5.0)
        d = st.number_input("Diâmetro do fio d [mm]", 0.5, 50.0, 5.0, step=0.5)
        D = st.number_input("Diâmetro médio Dm [mm]", 3.0, 250.0, 40.0, step=0.5)
        n = st.number_input("Espiras ativas n", 2.0, 50.0, 6.0, step=0.5)
        L0 = st.number_input("Comprimento livre L0 [mm]", 10.0, 630.0, 90.0, step=1.0)
        s1 = st.number_input("Deflexão s1 [mm]", 0.0, 300.0, 10.0, step=1.0)
        s2 = st.number_input("Deflexão s2 [mm]", 0.0, 300.0, 30.0, step=1.0)
        grau = st.selectbox("Qualidade DIN 2095", [1, 2, 3], index=1)
        regime = st.selectbox("Regime de carga", ["estatico", "dinamico"])

    inp = MolaCompressaoInput(
        nome_projeto=nome_projeto,
        material=BANCO_MATERIAIS[mat_sel],
        d=d, D=D, n=n, L0=L0, s1=s1, s2=s2, temp_c=temp_c,
        fabricacao=TipoFabricacao.FRIO,
        extremidade=TipoExtremidade.FECHADA_RETIFICADA,
        regime=RegimeCarga.DINAMICO if regime == "dinamico" else RegimeCarga.ESTATICO,
        grau_din2095=GrauQualidadeDIN2095(grau),
    )
    calc = CalculadoraMolaCompressao(inp)
    res = calc.calcular()

    with col_out:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Constante R", f"{res['constantes']['R_N_mm']} N/mm")
        m2.metric("Força F2", f"{res['pontos']['P2']['F_N']} N")
        m3.metric("Tensão τ2", f"{res['pontos']['P2']['tau_MPa']} MPa")
        m4.metric("Massa", f"{res['massa_kg']:.3f} kg")

        if res["alertas"]:
            for a in res["alertas"]:
                st.warning(a)
        else:
            st.success("Aprovada em todos os critérios verificados.")

        pdf_bytes = gerar_ficha_tecnica_pdf(calc, cliente="", codigo_desenho=nome_projeto)
        st.download_button(
            "Baixar Ficha Técnica (PDF)",
            data=pdf_bytes,
            file_name=f"ficha_tecnica_{mat_sel.lower()}.pdf",
            mime="application/pdf",
        )

        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(plotly_forca_deflexao(calc), use_container_width=True)
        with g2:
            st.plotly_chart(plotly_modulo_temperatura(calc), use_container_width=True)

        st.plotly_chart(plotly_limite_flambagem(calc), use_container_width=True)

        st.json(res)

# ---------------------------------------------------------------------------
# ABA 2: TRAÇÃO, TORÇÃO E PRATO
# ---------------------------------------------------------------------------
with aba_outros:
    tipo_m = st.radio("Tipo de mola", ["Tração", "Torção", "Mola Prato (Belleville)"], horizontal=True)
    mat_o = BANCO_MATERIAIS[st.selectbox("Material ", list(BANCO_MATERIAIS.keys()))]
    temp_o = st.number_input("Temperatura [°C]", 20.0, 550.0, 80.0)

    if tipo_m == "Tração":
        c1, c2 = st.columns(2)
        d_t = c1.number_input("Fio d [mm]", 0.5, 30.0, 4.0)
        D_t = c1.number_input("Dm [mm]", 5.0, 150.0, 32.0)
        n_t = c1.number_input("Espiras n", 2.0, 40.0, 10.0)
        L0_t = c2.number_input("L0 [mm]", 10.0, 400.0, 80.0)
        F0_t = c2.number_input("Pré-tensão F0 [N]", 0.0, 5000.0, 50.0)
        s_t = c2.number_input("Curso [mm]", 1.0, 200.0, 20.0)
        res_o = CalculadoraMolaTracao(
            MolaTracaoInput("Tração", mat_o, d_t, D_t, n_t, L0_t, F0_t, s_t, temp_o)
        ).calcular()
        st.json(res_o)

    elif tipo_m == "Torção":
        c1, c2 = st.columns(2)
        d_r = c1.number_input("Fio d [mm]", 0.5, 25.0, 3.0)
        D_r = c1.number_input("Dm [mm]", 5.0, 150.0, 24.0)
        n_r = c1.number_input("Espiras n", 1.5, 30.0, 6.0)
        ang = c2.number_input("Ângulo [°]", 1.0, 180.0, 45.0)
        braco = c2.number_input("Braço [mm]", 1.0, 300.0, 30.0)
        res_o = CalculadoraMolaTorcao(
            MolaTorcaoInput("Torção", mat_o, d_r, D_r, n_r, ang, braco, temp_o)
        ).calcular()
        st.json(res_o)

    else:
        c1, c2 = st.columns(2)
        De_p = c1.number_input("De [mm]", 10.0, 300.0, 80.0)
        Di_p = c1.number_input("Di [mm]", 5.0, 200.0, 40.5)
        t_p = c1.number_input("Espessura t [mm]", 0.5, 20.0, 4.0)
        h0_p = c2.number_input("Altura interna h0 [mm]", 0.2, 20.0, 2.2)
        s_p = c2.number_input("Deflexão por prato s [mm]", 0.1, 20.0, 1.5)
        ns = c2.number_input("Pratos em série", 1, 20, 2)
        np_ = c2.number_input("Pratos em paralelo", 1, 20, 1)
        res_o = CalculadoraMolaPrato(
            MolaPratoInput("Belleville", mat_o, De_p, Di_p, t_p, h0_p, s_p, int(ns), int(np_), temp_o)
        ).calcular()
        st.json(res_o)

# ---------------------------------------------------------------------------
# ABA 3: OTIMIZAÇÃO
# ---------------------------------------------------------------------------
with aba_otim:
    c1, c2 = st.columns(2)
    mat_opt = BANCO_MATERIAIS[c1.selectbox("Material para otimização", list(BANCO_MATERIAIS.keys()))]
    temp_opt = c1.number_input("Temperatura [°C] ", 20.0, 550.0, 300.0)
    F2_alvo = c1.number_input("Força alvo F2 [N]", 10.0, 50000.0, 1000.0)
    s2_opt = c2.number_input("Deflexão s2 [mm]", 1.0, 200.0, 40.0)
    obj = c2.selectbox("Minimizar", ["massa", "tensao"])

    if st.button("Executar otimização", type="primary"):
        with st.spinner("Otimizando dimensões via SciPy SLSQP..."):
            out = otimizar_mola_compressao(mat_opt, temp_opt, F2_alvo, s2_opt, objetivo=obj)
        if out["sucesso"]:
            st.success(f"Otimização concluída ({obj} minimizada).")
        else:
            st.warning(f"Convergência parcial: {out['mensagem']}")

        buf = io.BytesIO()
        fig = plotar_forca_deflexao(out["calculadora"])
        fig.savefig(buf, format="png", dpi=150)
        plt.close(fig)
        st.plotly_chart(plotly_forca_deflexao(out["calculadora"]), use_container_width=True)
        st.download_button("Baixar curva F × s (PNG)", buf.getvalue(), "mola_otimizada.png", "image/png")
        st.json(out["resultado"])
