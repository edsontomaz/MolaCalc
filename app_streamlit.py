import io
import matplotlib.pyplot as plt
import streamlit as st

from molas_engine import (
    BANCO_MATERIAIS,
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
    ClasseToleranciaFio,
    CondicaoAssentamento,
    GrauQualidadeDIN2095,
    MolaCompressaoInput,
    MolaPratoInput,
    MolaTorcaoInput,
    MolaTracaoInput,
    RegimeCarga,
    SerieMolaPrato,
    TipoExtremidade,
    TipoFabricacao,
)
from molas_desenho import (
    desenhar_compressao,
    desenhar_prato,
    desenhar_referencia_extremidades,
    desenhar_torcao,
    desenhar_tracao,
)
from molas_otimizador import otimizar_com_bitola_comercial, otimizar_mola_compressao
from molas_pdf import (
    gerar_ficha_tecnica_pdf,
    gerar_ficha_tecnica_prato_pdf,
    gerar_ficha_tecnica_torcao_pdf,
    gerar_ficha_tecnica_tracao_pdf,
)
from molas_plots import plotar_forca_deflexao
from molas_plots_plotly import (
    plotly_diagrama_goodman,
    plotly_forca_deflexao,
    plotly_limite_flambagem,
    plotly_modulo_temperatura,
    plotly_prato_forca_deflexao,
    plotly_relaxacao_termica,
    plotly_torcao_momento_angulo,
    plotly_tracao_forca_curso,
)

st.set_page_config(page_title="Calculadora de Molas — Vapor & Óleo", layout="wide")
st.title("Calculo de Molas")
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
        nt_in = st.number_input(
            "Espiras totais nt (0 = automático pela norma)",
            min_value=0.0,
            max_value=60.0,
            value=0.0,
            step=0.5,
            help="Se 0, calcula automaticamente: n + 2 (a frio) ou n + 1,5 (a quente) conforme EN 13906-1 §9.8.",
        )
        L0 = st.number_input("Comprimento livre L0 [mm]", 10.0, 630.0, 90.0, step=1.0)
        s1 = st.number_input("Deflexão s1 [mm]", 0.0, 300.0, 10.0, step=1.0)
        s2 = st.number_input("Deflexão s2 [mm]", 0.0, 300.0, 30.0, step=1.0)
        grau = st.selectbox(
            "Grau DIN 2095",
            [1, 2, 3],
            index=1,
            help="Grau 1 (Q = 0,63): alta precisão | Grau 2 (Q = 1,00): padrão | Grau 3 (Q = 1,60): tolerância ampla.",
        )
        regime = st.selectbox("Regime de carga", ["estatico", "dinamico"])
        fs_alvo = st.number_input(
            "Fator de segurança (FS)",
            min_value=1.0,
            max_value=5.0,
            value=1.25,
            step=0.05,
            help="Divide a tensão admissível do material (ex.: 1.25 deixa 25% de margem).",
        )
        classe_tol = st.selectbox(
            "Classe de tolerância do fio (EN 10218-2)",
            [ClasseToleranciaFio.AUTO, ClasseToleranciaFio.T3, ClasseToleranciaFio.T4, ClasseToleranciaFio.T5],
            format_func=lambda c: "Automática (EN 10270-2)" if c == ClasseToleranciaFio.AUTO else c.value,
        )
        rm_in = st.number_input(
            "Rm mínimo [MPa] (0 = usar padrão do material)",
            min_value=0.0, max_value=3000.0, value=0.0, step=50.0,
            help="Quando informado, calcula automaticamente τc_zul = 0,56 · Rm (EN 13906-1 §10.1.1).",
        )
        fab_sel = st.selectbox(
            "Processo de fabricação",
            [TipoFabricacao.FRIO, TipoFabricacao.QUENTE],
            format_func=lambda f: "Enrolada a frio (EN 10270 / ≤ 20 mm)" if f == TipoFabricacao.FRIO else "Enrolada a quente (EN 10089 / 8–100 mm)",
        )
        ext_sel = st.selectbox(
            "Tipo de extremidade",
            [TipoExtremidade.FECHADA_RETIFICADA, TipoExtremidade.FECHADA_NAO_RETIFICADA],
            format_func=lambda e: "Fechada e retificada (Fig. 1)" if e == TipoExtremidade.FECHADA_RETIFICADA else "Fechada sem retífica (Fig. 2)",
        )
        fig_ref_ext = desenhar_referencia_extremidades(ext_sel)
        st.pyplot(fig_ref_ext)
        plt.close(fig_ref_ext)
        dh_in = st.number_input("Furo / alojamento Dh [mm] (0 = não verificar)", min_value=0.0, value=0.0, step=0.5)
        dd_in = st.number_input("Guia / mandril Dd [mm] (0 = não verificar)", min_value=0.0, value=0.0, step=0.5)
        with st.expander("Verificações avançadas (EN 13906-1)"):
            fq_in = st.number_input(
                "Carga transversal FQ [N] (0 = não aplicar)",
                min_value=0.0, value=0.0, step=10.0,
                help="Calcula RQ, sQ e tensão combinada τmax conforme §9.13 Eqs. (21)–(28).",
            )
            vst_in = st.number_input(
                "Velocidade de impacto vSt [m/s] (0 = sem impacto)",
                min_value=0.0, value=0.0, step=0.5,
                help="Calcula τSt = vSt · √(2·10⁻³·ρ·G) conforme §9.15 Eq. (30).",
            )
            shot_peened = st.checkbox(
                "Mola jateada (shot-peened — ISO 26910-1)",
                value=False,
                help="Aplica envelope de Goodman tipo Fig. 19 (vs. Fig. 20 não jateada).",
            )
            corrosivo = st.checkbox(
                "Ambiente corrosivo / atrito lateral",
                value=False,
                help="Ativa aviso normativo da EN 13906-1 §6.8.2 e §10.3.",
            )

    inp = MolaCompressaoInput(
        nome_projeto=nome_projeto,
        material=BANCO_MATERIAIS[mat_sel],
        d=d, D=D, n=n, nt=nt_in if nt_in > 0 else None, L0=L0, s1=s1, s2=s2, temp_c=temp_c,
        fabricacao=fab_sel,
        extremidade=ext_sel,
        regime=RegimeCarga.DINAMICO if regime == "dinamico" else RegimeCarga.ESTATICO,
        grau_din2095=GrauQualidadeDIN2095(grau),
        fator_seguranca=fs_alvo,
        classe_tol_fio=classe_tol,
        rm_mpa=rm_in if rm_in > 0 else None,
        dh_alojamento_mm=dh_in if dh_in > 0 else None,
        dd_guia_mm=dd_in if dd_in > 0 else None,
        forca_transversal_N=fq_in,
        velocidade_impacto_m_s=vst_in,
        shot_peened=shot_peened,
        ambiente_corrosivo=corrosivo,
    )
    calc = CalculadoraMolaCompressao(inp)
    res = calc.calcular()

    with col_out:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Constante R", f"{res['constantes']['R_N_mm']} N/mm")
        m2.metric("Força F2", f"{res['pontos']['P2']['F_N']} N")
        m3.metric(
            "Tensão τ2",
            f"{res['pontos']['P2']['tau_MPa']} MPa",
            delta=f"FS real: {res['fator_seguranca_real']}",
        )
        m4.metric("Massa", f"{res['massa_kg']:.3f} kg")
        st.caption(
            f"Espiras: **n = {res['geometria']['n']}** ativas  |  "
            f"**nt = {res['geometria']['nt']}** totais  |  "
            f"Frequência natural fₑ = **{res['frequencia_natural_Hz']:.1f} Hz**  |  "
            f"A_L0 = **±{res['tolerancias_DIN2095']['A_L0_mm']:.2f} mm**  |  "
            f"A_F2 = **±{res['tolerancias_DIN2095']['A_F2_N']:.2f} N**"
        )
        tf = res["tolerancia_fio_EN10218_2"]
        st.caption(
            f"Fio {tf['classe']}: **d_max = {tf['d_max_mm']:.4f} mm** (±{tf['tol_mm']:.4f} mm)  |  "
            + (
                f"τc_zul = **{res['tau_c_zul_MPa']} MPa** ({res['origem_tau_c_zul']})"
                if res["tau_c_zul_MPa"]
                else f"τ_adm = **{res['tau_adm_MPa']} MPa**"
            )
        )
        ad_txt = f"±{res['tolerancias_DIN2095']['A_D_mm']:.2f} mm" if res["tolerancias_DIN2095"]["A_D_mm"] is not None else "n/d"
        dt = res["dilatacao_termica"]
        ret = res["retifica_EN15800"]
        st.caption(
            f"A_D = **{ad_txt}**  |  "
            f"Retífica (R/d) = **{ret['R_sobre_d_N_mm2']:.4f} N/mm²** ({ret['status']})  |  "
            f"A {res['temperatura_C']:.0f} °C: **De={dt['De_T_mm']:.2f}**, **Di={dt['Di_T_mm']:.2f}**, **L0={dt['L0_T_mm']:.2f} mm**"
        )
        extras = []
        if res["carga_transversal"] is not None:
            tr = res["carga_transversal"]
            extras.append(f"Transversal: **sQ = {tr['sQ_mm']:.2f} mm**, **τmax = {tr['tau_max_MPa']:.1f} MPa**")
        if res["tensao_impacto_MPa"] > 0:
            extras.append(f"Impacto: **τSt = {res['tensao_impacto_MPa']:.1f} MPa**")
        extras.append(f"Goodman: **N ≥ {res['N_limite_vida_infinita']:.0e}** ({'jateada' if shot_peened else 'não jateada'})")
        st.caption("  |  ".join(extras))

        fig_des = desenhar_compressao(calc)
        st.pyplot(fig_des)
        plt.close(fig_des)

        if res["alertas"]:
            for a in res["alertas"]:
                st.warning(a)
        else:
            st.info("Nenhum limite implementado foi excedido; o projeto requer validação técnica.")

        for aviso in res["avisos"]:
            st.warning(aviso)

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

        g3, g4 = st.columns(2)
        with g3:
            st.plotly_chart(plotly_diagrama_goodman(calc), use_container_width=True)
        with g4:
            st.plotly_chart(plotly_relaxacao_termica(calc), use_container_width=True)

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
        calc_trac = CalculadoraMolaTracao(
            MolaTracaoInput("Tração", mat_o, d_t, D_t, n_t, L0_t, F0_t, s_t, temp_o)
        )
        res_o = calc_trac.calcular()
        fig_o = desenhar_tracao(calc_trac)
        st.pyplot(fig_o)
        plt.close(fig_o)
        st.plotly_chart(plotly_tracao_forca_curso(calc_trac), use_container_width=True)
        st.download_button(
            "Baixar Ficha Técnica — Tração (PDF)",
            data=gerar_ficha_tecnica_tracao_pdf(calc_trac),
            file_name="ficha_tecnica_tracao.pdf",
            mime="application/pdf",
        )
        st.json(res_o)

    elif tipo_m == "Torção":
        c1, c2 = st.columns(2)
        d_r = c1.number_input("Fio d [mm]", 0.5, 25.0, 3.0)
        D_r = c1.number_input("Dm [mm]", 5.0, 150.0, 24.0)
        n_r = c1.number_input("Espiras n", 1.5, 30.0, 6.0)
        ang = c2.number_input("Ângulo [°]", 1.0, 180.0, 45.0)
        braco = c2.number_input("Braço [mm]", 1.0, 300.0, 30.0)
        calc_torc = CalculadoraMolaTorcao(
            MolaTorcaoInput("Torção", mat_o, d_r, D_r, n_r, ang, braco, temp_o)
        )
        res_o = calc_torc.calcular()
        fig_o = desenhar_torcao(calc_torc)
        st.pyplot(fig_o)
        plt.close(fig_o)
        st.plotly_chart(plotly_torcao_momento_angulo(calc_torc), use_container_width=True)
        st.download_button(
            "Baixar Ficha Técnica — Torção (PDF)",
            data=gerar_ficha_tecnica_torcao_pdf(calc_torc),
            file_name="ficha_tecnica_torcao.pdf",
            mime="application/pdf",
        )
        st.json(res_o)

    else:
        c1, c2 = st.columns(2)
        De_p = c1.number_input("De [mm]", 10.0, 300.0, 80.0)
        Di_p = c1.number_input("Di [mm]", 5.0, 200.0, 40.5)
        t_p = c1.number_input("Espessura t [mm]", 0.5, 20.0, 4.0)
        serie_sel = c1.selectbox(
            "Série (DIN 2093 / EN 16983)",
            [SerieMolaPrato.SERIE_A, SerieMolaPrato.SERIE_B, SerieMolaPrato.SERIE_C],
            format_func=lambda s: s.value,
            index=1,
        )
        h0_p = c2.number_input("Altura interna h0 [mm]", 0.2, 20.0, 2.2)
        s_p = c2.number_input("Deflexão por prato s [mm]", 0.1, 20.0, 1.5)
        ns = c2.number_input("Pratos em série", 1, 20, 2)
        np_ = c2.number_input("Pratos em paralelo", 1, 20, 1)
        calc_prato = CalculadoraMolaPrato(
            MolaPratoInput("Belleville", mat_o, De_p, Di_p, t_p, h0_p, s_p, int(ns), int(np_), temp_o, serie=serie_sel)
        )
        res_o = calc_prato.calcular()
        st.info(f"Relação h0/t = {res_o['razao_h0_t']} — {res_o['perfil_curva']}")
        fig_o = desenhar_prato(calc_prato)
        st.pyplot(fig_o)
        plt.close(fig_o)
        st.plotly_chart(plotly_prato_forca_deflexao(calc_prato), use_container_width=True)
        st.download_button(
            "Baixar Ficha Técnica — Mola Prato (PDF)",
            data=gerar_ficha_tecnica_prato_pdf(calc_prato),
            file_name="ficha_tecnica_prato.pdf",
            mime="application/pdf",
        )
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
    fs_opt = c2.number_input("Fator de segurança (FS) ", 1.0, 5.0, 1.25, step=0.05)
    usar_bitola = c1.checkbox("Arredondar d para bitola comercial", value=True)
    modo_bitola = c2.selectbox(
        "Critério de arredondamento",
        ["auto", "mais_proxima", "acima"],
        format_func=lambda m: {
            "auto": "Automático (testa abaixo e acima)",
            "mais_proxima": "Bitola mais próxima",
            "acima": "Bitola imediatamente superior",
        }[m],
        disabled=not usar_bitola,
    )

    if st.button("Executar otimização", type="primary"):
        with st.spinner("Otimizando dimensões via SciPy SLSQP..."):
            if usar_bitola:
                out = otimizar_com_bitola_comercial(
                    mat_opt, temp_opt, F2_alvo, s2_opt,
                    objetivo=obj,
                    fator_seguranca=fs_opt,
                    modo_arredondamento=modo_bitola,
                )
            else:
                out = otimizar_mola_compressao(
                    mat_opt, temp_opt, F2_alvo, s2_opt,
                    objetivo=obj,
                    fator_seguranca=fs_opt,
                )

        if out["sucesso"]:
            st.success(f"Otimização concluída ({obj} minimizada).")
        else:
            st.warning(f"Convergência parcial: {out['mensagem']}")

        if usar_bitola:
            rc = out["resultado_continuo"]["geometria"]
            rf = out["resultado"]["geometria"]
            st.info(
                f"Contínuo → **d = {rc['d_mm']:.3f} mm**, Dm = {rc['D_mm']:.2f} mm, n = {rc['n']:.2f}, L0 = {rc['L0_mm']:.2f} mm  \n"
                f"Comercial → **d = {rf['d_mm']:.2f} mm**, Dm = {rf['D_mm']:.2f} mm, n = {rf['n']:.2f}, L0 = {rf['L0_mm']:.2f} mm"
            )

        buf = io.BytesIO()
        fig = plotar_forca_deflexao(out["calculadora"])
        fig.savefig(buf, format="png", dpi=150)
        plt.close(fig)
        st.plotly_chart(plotly_forca_deflexao(out["calculadora"]), use_container_width=True)
        st.download_button("Baixar curva F × s (PNG)", buf.getvalue(), "mola_otimizada.png", "image/png")
        st.json(out["resultado"])
