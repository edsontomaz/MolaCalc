"""Regressões de verificação, executáveis também sem pytest."""
import unittest
from molas_engine import BANCO_MATERIAIS, CalculadoraMolaCompressao, MolaCompressaoInput

class TestValidacao(unittest.TestCase):
    def caso(self, **kw):
        dados = dict(nome_projeto='Vapor', material=BANCO_MATERIAIS['NIMONIC_90'], d=8, D=57, n=9.5,
                     nt=11.5, L0=166, s1=20, s2=52, temp_c=500, tau_adm=500)
        dados.update(kw)
        return CalculadoraMolaCompressao(MolaCompressaoInput(**dados)).calcular()

    def test_vapor_e_espectro(self):
        r = self.caso(espectro_ciclos=[(150, 750, 100000)])
        self.assertAlmostEqual(r['constantes']['R_N_mm'], 20.662, places=3)
        self.assertAlmostEqual(r['pontos']['P2']['F_N'], 1074.44, places=2)
        self.assertAlmostEqual(r['palmgren_miner']['dano_total_D'], 2.3252, places=4)
        self.assertIsNone(r['relaxacao_48h']['relaxacao_48h_pct'])
        self.assertTrue(r['relaxacao_48h']['estimativa_fora_faixa'])
        self.assertTrue(any('Relaxação' in aviso for aviso in r['avisos']))

    def test_temperatura_fora_curva(self):
        r = self.caso(temp_c=600)
        self.assertTrue(any('fora da curva' in aviso for aviso in r['avisos']))

    def test_limite_bloco_nao_substitui_limite_trabalho(self):
        r = self.caso(material=BANCO_MATERIAIS['EN_10270_1_SH'], d=5, D=40, n=6, nt=None,
                      L0=90, s1=0, s2=20, temp_c=20, tau_adm=None, rm_mpa=1600)
        self.assertEqual(r['tau_c_zul_MPa'], 896)
        self.assertEqual(r['tau_adm_MPa'], 885.87)

if __name__ == '__main__':
    unittest.main()
