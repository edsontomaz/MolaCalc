import pytest

from molas_engine import (
    BANCO_MATERIAIS,
    CalculadoraMolaCompressao,
    CalculadoraMolaPrato,
    CalculadoraMolaTorcao,
    CalculadoraMolaTracao,
    GrauQualidadeDIN2095,
    MolaCompressaoInput,
    MolaPratoInput,
    MolaTorcaoInput,
    MolaTracaoInput,
    TipoExtremidade,
    TipoFabricacao,
)
from molas_otimizador import otimizar_mola_compressao
from molas_pdf import gerar_ficha_tecnica_pdf


@pytest.mark.parametrize(
    "temp_c, r_esperado, f2_esperado",
    [
        (20.0, 24.009, 1248.47),
        (300.0, 21.972, 1142.54),
        (500.0, 20.662, 1074.44),
    ],
)
def test_weg_10013078446_vapor(temp_c: float, r_esperado: float, f2_esperado: float):
    inp = MolaCompressaoInput(
        nome_projeto=f"WEG 10013078446 ({int(temp_c)} °C)",
        material=BANCO_MATERIAIS["NIMONIC_90"],
        d=8.0,
        D=57.0,
        n=9.5,
        nt=11.5,
        L0=166.0,
        s1=20.0,
        s2=52.0,
        temp_c=temp_c,
        fabricacao=TipoFabricacao.FRIO,
        extremidade=TipoExtremidade.FECHADA_RETIFICADA,
        tau_adm=500.0,
    )
    res = CalculadoraMolaCompressao(inp).calcular()

    assert res["constantes"]["R_N_mm"] == pytest.approx(r_esperado, abs=0.01)
    assert res["pontos"]["P2"]["F_N"] == pytest.approx(f2_esperado, abs=0.1)
    assert res["flambagem"]["estavel"] is True
    assert res["alertas"] == []


def test_tgm_br010101_oleo_80c():
    inp = MolaCompressaoInput(
        nome_projeto="TGM BR010101 (Óleo 80 °C)",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],
        d=6.0,
        D=69.5,
        n=3.0,
        nt=5.0,
        L0=110.0,
        s1=15.0,
        s2=50.0,
        temp_c=80.0,
        fabricacao=TipoFabricacao.FRIO,
        extremidade=TipoExtremidade.FECHADA_RETIFICADA,
        grau_din2095=GrauQualidadeDIN2095.GRAU_2,
        tau_adm=885.87,
    )
    res = CalculadoraMolaCompressao(inp).calcular()

    assert res["constantes"]["R_N_mm"] == pytest.approx(12.913, abs=0.01)
    assert res["pontos"]["P2"]["F_N"] == pytest.approx(645.66, abs=0.1)
    assert res["pontos"]["P2"]["tau_MPa"] == pytest.approx(529.02, abs=0.1)
    assert res["flambagem"]["estavel"] is True
    assert res["alertas"] == []


def test_src_molas_19161263_geometria():
    inp = MolaCompressaoInput(
        nome_projeto="SRC Molas 19161263",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],
        d=1.50,
        D=9.50,
        n=11.50,
        nt=13.00,
        L0=60.00,
        s1=10.0,
        s2=25.0,
        temp_c=20.0,
    )
    res = CalculadoraMolaCompressao(inp).calcular()

    assert res["geometria"]["De_mm"] == pytest.approx(11.00, abs=0.01)
    assert res["geometria"]["Di_mm"] == pytest.approx(8.00, abs=0.01)
    assert res["geometria"]["w"] == pytest.approx(6.333, abs=0.01)
    assert res["constantes"]["R_N_mm"] == pytest.approx(5.231, abs=0.03)


def test_src_molas_19161145_referencia():
    """Referência SRC Molas 19161145 (forças da folha original em kgf)."""
    kgf_para_n = 9.80665
    inp = MolaCompressaoInput(
        nome_projeto="SRC Molas 19161145",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],
        d=1.50,
        D=12.50,
        n=12.00,
        nt=13.50,
        L0=60.00,
        s1=11.14,
        s2=26.00,
        temp_c=20.0,
    )
    res = CalculadoraMolaCompressao(inp).calcular()

    assert res["geometria"]["De_mm"] == pytest.approx(14.00, abs=0.01)
    assert res["geometria"]["Di_mm"] == pytest.approx(11.00, abs=0.01)
    assert res["geometria"]["w"] == pytest.approx(8.33, abs=0.01)
    assert res["constantes"]["R_N_mm"] == pytest.approx(2.20, abs=0.03)
    assert res["pontos"]["P2"]["F_N"] == pytest.approx(5.83 * kgf_para_n, rel=0.02)


def test_mola_tracao_torcao_prato():
    mat = BANCO_MATERIAIS["EN_10270_2_VD"]

    res_trac = CalculadoraMolaTracao(
        MolaTracaoInput("Teste Tração", mat, d=4.0, D=32.0, n=10.0, L0=80.0, F0=50.0, s_trabalho=20.0, temp_c=80.0)
    ).calcular()
    assert res_trac["F_max_N"] > res_trac["F0_N"]
    assert res_trac["tau_k_max_MPa"] > res_trac["tau_max_MPa"]

    res_torc = CalculadoraMolaTorcao(
        MolaTorcaoInput("Teste Torção", mat, d=3.0, D=24.0, n=6.0, angulo_graus=45.0, braco_mm=30.0, temp_c=20.0)
    ).calcular()
    assert res_torc["momento_Nmm"] > 0
    assert res_torc["sigma_max_MPa"] > res_torc["sigma_nom_MPa"]

    res_prato = CalculadoraMolaPrato(
        MolaPratoInput("Teste Prato", mat, De=80.0, Di=40.5, t=4.0, h0=2.2, s=1.5, empilhamento_serie=2, empilhamento_paralelo=2)
    ).calcular()
    assert res_prato["F_conjunto_N"] == pytest.approx(2.0 * res_prato["F_prato_N"], abs=0.05)
    assert res_prato["s_conjunto_mm"] == pytest.approx(3.0, abs=0.01)


def test_otimizador_atinge_forca_alvo():
    out = otimizar_mola_compressao(
        material=BANCO_MATERIAIS["NIMONIC_90"],
        temp_c=300.0,
        F2_alvo=1000.0,
        s2=40.0,
        objetivo="massa",
    )
    res = out["resultado"]
    assert res["pontos"]["P2"]["F_N"] == pytest.approx(1000.0, rel=0.03)
    assert res["massa_kg"] > 0


def test_geracao_pdf_bytes(tmp_path):
    calc = CalculadoraMolaCompressao(
        MolaCompressaoInput(
            nome_projeto="WEG PDF Teste",
            material=BANCO_MATERIAIS["NIMONIC_90"],
            d=8.0,
            D=57.0,
            n=9.5,
            nt=11.5,
            L0=166.0,
            s1=20.0,
            s2=52.0,
            temp_c=500.0,
        )
    )
    caminho_pdf = tmp_path / "ficha_teste.pdf"
    pdf_bytes = gerar_ficha_tecnica_pdf(calc, caminho_saida=str(caminho_pdf), cliente="WEG", codigo_desenho="10013078446")

    assert pdf_bytes.startswith(b"%PDF")
    assert caminho_pdf.exists()
    assert caminho_pdf.stat().st_size > 10_000


def test_tolerancias_af_al0_e_frequencia_natural():
    inp = MolaCompressaoInput(
        nome_projeto="TGM BR010101 (Óleo 80 °C)",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],
        d=6.0,
        D=69.5,
        n=3.0,
        nt=5.0,
        L0=110.0,
        s1=15.0,
        s2=50.0,
        temp_c=80.0,
        grau_din2095=GrauQualidadeDIN2095.GRAU_2,
    )
    res = CalculadoraMolaCompressao(inp).calcular()
    tol = res["tolerancias_DIN2095"]

    assert tol["k_f"] > 1.0
    assert tol["A_L0_mm"] > 0.0
    assert tol["A_F2_N"] > tol["A_F1_N"] > 0.0
    assert res["frequencia_natural_Hz"] > 10.0
    assert res["relaxacao_48h"]["relaxacao_48h_pct"] is None
    assert res["relaxacao_48h"]["estimativa_fora_faixa"]
    assert "aprovado_vida_infinita" in res["goodman"]


from molas_engine import ClasseToleranciaFio, tolerancia_fio_en10218_2
from molas_pdf import (
    gerar_ficha_tecnica_prato_pdf,
    gerar_ficha_tecnica_torcao_pdf,
    gerar_ficha_tecnica_tracao_pdf,
)


def test_tolerancia_fio_en10218_2_e_tau_c_zul():
    assert tolerancia_fio_en10218_2(0.5)["classe"] == "T5"
    assert tolerancia_fio_en10218_2(5.0)["classe"] == "T4"
    assert tolerancia_fio_en10218_2(12.0)["classe"] == "T3"

    inp = MolaCompressaoInput(
        nome_projeto="Teste d_max e Rm",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],
        d=5.0, D=40.0, n=6.0, L0=90.0, s2=20.0,
        classe_tol_fio=ClasseToleranciaFio.AUTO,
        rm_mpa=1600.0,
    )
    res = CalculadoraMolaCompressao(inp).calcular()
    assert res["tolerancia_fio_EN10218_2"]["d_max_mm"] == pytest.approx(5.075, abs=0.001)
    assert res["tau_c_zul_MPa"] == pytest.approx(896.0, abs=0.1)


def test_pdfs_tracao_torcao_prato():
    mat = BANCO_MATERIAIS["EN_10270_2_VD"]
    c_tr = CalculadoraMolaTracao(MolaTracaoInput("T", mat, 4.0, 32.0, 10.0, 80.0, 50.0, 20.0, 80.0))
    c_to = CalculadoraMolaTorcao(MolaTorcaoInput("R", mat, 3.0, 24.0, 6.0, 45.0, 30.0, 20.0))
    c_pr = CalculadoraMolaPrato(MolaPratoInput("P", mat, 80.0, 40.5, 4.0, 2.2, 1.5, 2, 2))

    assert gerar_ficha_tecnica_tracao_pdf(c_tr).startswith(b"%PDF")
    assert gerar_ficha_tecnica_torcao_pdf(c_to).startswith(b"%PDF")
    assert gerar_ficha_tecnica_prato_pdf(c_pr).startswith(b"%PDF")


from molas_otimizador import BITOLAS_COMERCIAIS_MM, otimizar_com_bitola_comercial


def test_otimizador_bitola_comercial():
    out = otimizar_com_bitola_comercial(
        material=BANCO_MATERIAIS["NIMONIC_90"],
        temp_c=500.0,
        F2_alvo=1000.0,
        s2=40.0,
        objetivo="massa",
        fator_seguranca=1.2,
    )
    res = out["resultado"]
    assert out["d_comercial_mm"] in BITOLAS_COMERCIAIS_MM
    assert res["geometria"]["d_mm"] == out["d_comercial_mm"]
    assert res["pontos"]["P2"]["F_N"] == pytest.approx(1000.0, rel=0.03)
    assert res["flambagem"]["estavel"] is True


from molas_engine import tau_c_zul_quente_en10089, tolerancia_diametro_ad_en15800


def test_ad_retifica_dilatacao_e_quente():
    # EN 15800 Tabela 3: D=50 (40..50), w=10 (8..14), Grau 2 -> ±0,80 mm
    assert tolerancia_diametro_ad_en15800(50.0, 10.0, 2) == 0.80
    assert tolerancia_diametro_ad_en15800(250.0, 10.0, 2) is None

    # EN 13906-1 Fig. 7 (a quente)
    assert tau_c_zul_quente_en10089(20.0) == pytest.approx(835.0, abs=15.0)
    assert tau_c_zul_quente_en10089(60.0) == pytest.approx(710.0, abs=15.0)

    # Dilatação térmica em vapor (500 °C) e retífica R/d
    inp = MolaCompressaoInput(
        nome_projeto="Vapor 500C",
        material=BANCO_MATERIAIS["NIMONIC_90"],
        d=5.0, D=50.0, n=6.0, L0=100.0, s2=20.0,
        temp_c=500.0,
        dh_alojamento_mm=56.0,
    )
    res = CalculadoraMolaCompressao(inp).calcular()
    assert res["dilatacao_termica"]["De_T_mm"] > res["geometria"]["De_mm"]
    assert res["tolerancias_DIN2095"]["A_D_mm"] == 0.80
    assert res["retifica_EN15800"]["R_sobre_d_N_mm2"] > 0.0


def test_fisica_avancada_en13906_1():
    inp = MolaCompressaoInput(
        nome_projeto="Teste Física EN 13906-1",
        material=BANCO_MATERIAIS["EN_10270_2_VD"],
        d=4.0, D=32.0, n=6.0, L0=80.0, s1=10.0, s2=30.0,
        temp_c=80.0,
        forca_transversal_N=15.0,
        velocidade_impacto_m_s=2.0,
        shot_peened=True,
        ambiente_corrosivo=False,
        espectro_ciclos=[(150.0, 450.0, 5e5), (150.0, 750.0, 1e4)],
    )
    res = CalculadoraMolaCompressao(inp).calcular()

    # Carga transversal
    assert res["carga_transversal"] is not None
    assert res["carga_transversal"]["sQ_mm"] > 0.0
    assert res["carga_transversal"]["tau_max_MPa"] > res["pontos"]["P2"]["tau_MPa"]

    # Tensão de impacto Eq. (30)
    assert res["tensao_impacto_MPa"] > 50.0

    # Shot-peening e Goodman
    assert res["shot_peening"]["viavel"] is True
    assert res["N_limite_vida_infinita"] == 10_000_000

    # Palmgren-Miner
    assert res["palmgren_miner"] is not None
    assert res["palmgren_miner"]["dano_total_D"] >= 0.0


def test_src_molas_19161144():
    inp = MolaCompressaoInput(
        nome_projeto="WEG TGM 19161144 (Classe_C64)",
        material=BANCO_MATERIAIS["EN_10270_1_SH"],  # G = 81_500 MPa a 20 °C
        d=3.50,
        D=24.50,
        n=9.50,
        nt=11.00,
        L0=66.00,
        s1=7.18,
        s2=16.75,
        temp_c=20.0,
        fabricacao=TipoFabricacao.FRIO,
        extremidade=TipoExtremidade.FECHADA_RETIFICADA,
        tau_adm=994.0,  # 101,36 kgf/mm² × 9,80665
        d_max=3.50,     # fixa nominal para comparar direto com a folha SRC Molas
    )
    res = CalculadoraMolaCompressao(inp).calcular()
    g = res["geometria"]
    p1 = res["pontos"]["P1"]
    p2 = res["pontos"]["P2"]

    # Geometria e rigidez
    assert g["w"] == pytest.approx(7.00, abs=0.01)
    assert g["De_mm"] == pytest.approx(28.00, abs=0.01)
    assert g["Di_mm"] == pytest.approx(21.00, abs=0.01)
    assert g["nt"] == pytest.approx(11.00, abs=0.01)
    assert res["constantes"]["R_N_mm"] == pytest.approx(10.94, abs=0.05)  # 1,12 kgf/mm

    # Pontos P1 e P2 (força em N e tensão corrigida τk em MPa)
    assert p1["L_mm"] == pytest.approx(58.82, abs=0.02)
    assert p1["F_N"] == pytest.approx(78.55, abs=0.5)       # 8,01 kgf
    assert p1["tau_k_MPa"] == pytest.approx(137.10, abs=1.0)  # 13,98 kgf/mm²

    assert p2["L_mm"] == pytest.approx(49.25, abs=0.02)
    assert p2["F_N"] == pytest.approx(183.19, abs=0.5)      # 18,68 kgf
    assert p2["tau_k_MPa"] == pytest.approx(319.99, abs=1.5)  # 32,63 kgf/mm²

    # Lc pela EN 13906-1 (nt · d_max = 11,0 × 3,50 = 38,50 mm)
    # Na folha SRC Molas consta Lbl = (Ig - 0,5) × d = 36,75 mm
    assert g["Lc_mm"] == pytest.approx(38.50, abs=0.05)
