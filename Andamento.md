# Andamento.md — Molacalc

Documento de acompanhamento de modificações, andamento atual e pendências do projeto **Molacalc** (cálculo, otimização e análise de molas industriais para ambientes de **vapor** e **óleo**, conforme EN 13906-1:2013 e DIN 2095).

---

## Estado atual (2026-12-23)

- **Concluído e validado localmente:**
  - Instalado **Python 3.12.8** (64-bit) com inclusão automática no `PATH` e dependências `numpy`, `scipy`, `matplotlib` e `streamlit`.
  - Criado e validado o módulo inicial [calculadora_molas.py](file:///d:/VsCode/Molacalc/calculadora_molas.py) sem dependências externas, contendo banco de materiais (`EN 10270-1/2/3`, `Nimonic 90`), verificação de flambagem, tolerâncias DIN 2095 e presets reais:
    - **WEG 10013078446 (Vapor — Nimonic 90):** validado a 20 °C (`R = 24.009 N/mm`, `F2 = 1248.47 N`), 300 °C (`R = 21.972 N/mm`, `F2 = 1142.54 N`) e 500 °C (`R = 20.662 N/mm`, `F2 = 1074.44 N`) — todos aprovados e incondicionalmente estáveis.
    - **TGM BR010101 (Óleo — EN 10270-1 SH, 80 °C):** validado (`R = 12.913 N/mm`, `F2 = 645.66 N`, `tau2 = 529.02 MPa`) — aprovado e incondicionalmente estável.
  - **Núcleo modular ([molas_engine.py](file:///d:/VsCode/Molacalc/molas_engine.py)):**
    - `BANCO_MATERIAIS` compartilhado com `E(T)` e `G(T)` (interpolação de curva experimental e fórmula linear EN 13906-1).
    - `CalculadoraMolaCompressao` (EN 13906-1 / DIN 2095, incluindo cálculo de massa em kg).
    - `CalculadoraMolaTracao` (EN 13906-2, incluindo pré-tensão `F0` e estimativa de flexão no gancho).
    - `CalculadoraMolaTorcao` (EN 13906-3, rigidez angular e tensão de flexão interna).
    - `CalculadoraMolaPrato` (DIN 2092 / Belleville, empilhamento série/paralelo e tensões no bordo).
  - **Gráficos e painéis ([molas_plots.py](file:///d:/VsCode/Molacalc/molas_plots.py)):**
    - Curva Força × Deflexão (`F × s`) com marcações de `P1`, `P2`, `sn` e `sc`.
    - Curva de queda do módulo de cisalhamento `G(T)` com ponto de operação destacado.
    - Limite teórico de flambagem (`s/L0` vs. `ν·L0/D`) conforme Figura 6 da EN 13906-1.
    - Exportação de painel único em PNG (`salvar_relatorio_png`).
  - **Otimização ([molas_otimizador.py](file:///d:/VsCode/Molacalc/molas_otimizador.py)):**
    - Otimização restrita via `scipy.optimize.minimize` (`SLSQP`) para minimizar **massa** ou **tensão** atendendo `F2_alvo` em `s2`, com restrições de índice (`4 ≤ w ≤ 20`), tensão admissível, folga mínima e flambagem.
  - **Gráficos interativos ([molas_plots_plotly.py](file:///d:/VsCode/Molacalc/molas_plots_plotly.py)):**
    - Versões interativas com Plotly (`plotly_forca_deflexao`, `plotly_modulo_temperatura` e `plotly_limite_flambagem`) com zoom, pan, tooltips detalhados e legenda interativa, integradas ao [app_streamlit.py](file:///d:/VsCode/Molacalc/app_streamlit.py).
  - **Interface web interativa ([app_streamlit.py](file:///d:/VsCode/Molacalc/app_streamlit.py)):**
    - Três abas: **Compressão + Gráficos** (interface neutra com seletor de ambiente Óleo/Vapor/Personalizado, nome livre de projeto, gráficos Plotly e botão de download da ficha técnica em PDF), **Tração / Torção / Prato** e **Otimização (SciPy)** com gráfico Plotly e download da curva otimizada em PNG.
  - **Exportação de ficha técnica em PDF ([molas_pdf.py](file:///d:/VsCode/Molacalc/molas_pdf.py)):**
    - Geração de PDF A4 via ReportLab com cabeçalho, tabela geométrica, pontos de operação (`P1`, `P2`, `Pn`, `Pbl`), tolerâncias DIN 2095, parecer de verificação e os 3 gráficos do `molas_plots.py`.
  - **API REST ([api_fastapi.py](file:///d:/VsCode/Molacalc/api_fastapi.py)):**
    - Endpoints `/materiais`, `/calcular/compressao`, `/relatorio/compressao.pdf` e `/otimizar/compressao` com Swagger em `/docs`.
  - **Testes automatizados ([test_molas.py](file:///d:/VsCode/Molacalc/test_molas.py)):**
    - Suíte `pytest` com 8 testes aprovados cobrindo WEG 10013078446 (20/300/500 °C), TGM BR010101 (80 °C), SRC Molas 19161263, Tração/Torção/Prato, otimizador SLSQP e geração de PDF.

---

## Como executar localmente

```bash
pip install numpy scipy matplotlib streamlit
streamlit run app_streamlit.py
```

---

## Próximos passos / Pendências

- [x] Salvar `molas_engine.py`, `molas_plots.py`, `molas_otimizador.py` e `app_streamlit.py` em `d:/VsCode/Molacalc/`.
- [x] Instalar dependências (`numpy`, `scipy`, `matplotlib`, `streamlit`) e validar a execução de `app_streamlit.py`.
- [ ] Adicionar cálculo exato das tolerâncias de força (`A_F`) e comprimento livre (`A_L0`) usando as equações de `k_f` e `a_F` da norma (além de `Q`, `e1` e `e2`).
- [x] Implementar exportação de ficha técnica em PDF (modelo baseado em DIN 2099 / Anexo B) com gráficos e status de aprovação.
- [x] Criar suíte de testes automatizados (`pytest`) cobrindo os presets WEG 10013078446, TGM BR010101 e SRC Molas 19161263.
- [ ] Adicionar cálculo de frequência natural de ressonância (`f_e`) e curvas de relaxação térmica / Goodman no relatório.
- [x] Inicializar repositório Git, criar `requirements.txt` e enviar para `https://github.com/edsontomaz/MolaCalc.git`.
