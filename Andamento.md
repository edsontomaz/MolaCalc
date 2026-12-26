# Andamento.md — Molacalc

Documento de acompanhamento de modificações, andamento atual e pendências do projeto **Molacalc** (cálculo, otimização e análise de molas industriais para ambientes de **vapor** e **óleo**, conforme EN 13906-1:2013 e DIN 2095).

---

## Estado atual (2026-12-26)

- **Entregas de 2026-12-26 (branch `correcao-validacao-molas` / Next.js + validação):**
  - **Alinhamento normativo e avisos transparentes:** cálculos mantidos como preliminares até validação com normas oficiais e dados do fabricante; seleção de material inválido falha explicitamente; relaxação fora da faixa retorna dados insuficientes; `G(T)` fora da curva cadastrada é sinalizado; dano acumulado Palmgren–Miner integrado ao motor TS.
  - **Tolerância de fio e verificação separada de tensões ([engine.ts](file:///d:/VsCode/Molacalc/src/lib/springs/engine.ts)):** adicionadas `resolverToleranciaFio` (`EN 10218-2` `AUTO`/`T3`/`T4`/`T5`, `DIN 2076 C` e `MANUAL` via `dMaxOverride`) e `verificarTensoesSeparadas` (separando estático, dinâmico e bloco sólido `tauCZul`).
  - **Curso de operação e overrides legados ([page.tsx](file:///d:/VsCode/Molacalc/src/app/page.tsx)):** renomeados os rótulos `Curso [mm] (s2 - s1)` / `Curso (s2 - s1)`, adicionado o campo independente **`Curso de operação h [mm]`** (`s_op = s1 + h`, `L_op`, `F_op`, `τk_op`), exibição explícita de **`Ln`** e **`Lbl / Lc`** nos KPIs e SVG, severidade separada nos alertas de curso (`sn` amarelo vs. `sc` vermelho) e overrides opcionais `d_max` e `Sa` manuais (DIN 2089 / desenhos legados).
  - **Tabelas por temperatura e correções visuais ([page.tsx](file:///d:/VsCode/Molacalc/src/app/page.tsx), [SpringDrawingSvg.tsx](file:///d:/VsCode/Molacalc/src/components/SpringDrawingSvg.tsx), [SpringCharts.tsx](file:///d:/VsCode/Molacalc/src/components/SpringCharts.tsx)):** adicionadas as tabelas dinâmicas por temperatura (`F1/F2/Fn/Fbl~` com `± A_F` e `G/τi/τikn/C`, com `break-inside-avoid` para PDF/impressão), separação vertical automática dos rótulos `F2`/`sn` no SVG e formatação inteira do eixo X/tooltip em `G(T)`.
  - **Validação:** `npx tsc --noEmit` (`exit 0`) e `npm test` (**8/8 testes aprovados** no motor TS), além de `unittest` e geração de PDF em Python. Pendente: confrontar tabelas com edições oficiais das normas e dados de materiais aprovados para liberação de fabricação.

- **Arquitetura Unificada 100% Next.js 16 + React 19 + TypeScript + Tailwind CSS 4 (sem Nexus):**
  - Configurado [.npmrc](file:///d:/VsCode/Molacalc/.npmrc) apontando exclusivamente para `https://registry.npmjs.org/` (zero dependência de `nexus3.weg.net`) e atualizado [.gitignore](file:///d:/VsCode/Molacalc/.gitignore) incluindo `*.tsbuildinfo`.
  - Criados [package.json](file:///d:/VsCode/Molacalc/package.json), [tsconfig.json](file:///d:/VsCode/Molacalc/tsconfig.json), [next.config.mjs](file:///d:/VsCode/Molacalc/next.config.mjs) e [postcss.config.mjs](file:///d:/VsCode/Molacalc/postcss.config.mjs).
  - Motor completo em TypeScript em [materials.ts](file:///d:/VsCode/Molacalc/src/lib/springs/materials.ts), [engine.ts](file:///d:/VsCode/Molacalc/src/lib/springs/engine.ts), [optimizer.ts](file:///d:/VsCode/Molacalc/src/lib/springs/optimizer.ts) (otimizadores de **Compressão**, **Tração**, **Torção** e **Mola Prato DIN 2093**) e testes em [springs.test.ts](file:///d:/VsCode/Molacalc/src/lib/springs/springs.test.ts) (`npm test`: 5/5 aprovados).
  - Desenhos técnicos cotados em SVG nativo ([SpringDrawingSvg.tsx](file:///d:/VsCode/Molacalc/src/components/SpringDrawingSvg.tsx)): **Compressão** (DIN 2095 Fig. 1/2 com cotas `s1`/`s2`), **Tração** (EN 13906-2), **Torção** (EN 13906-3) e **Mola Prato** (empilhamento dinâmico `<>` / `<<` / `<< >>` com download `.svg`).
  - Gráficos interativos Recharts ([SpringCharts.tsx](file:///d:/VsCode/Molacalc/src/components/SpringCharts.tsx)): **Compressão** (`F × s`, `G(T)`, Goodman, relaxação 48 h), **Tração** (`F × s`), **Torção** (`M × α`) e **Mola Prato** (`F × s`).
  - Interface padrão Turbimax-v4 ([page.tsx](file:///d:/VsCode/Molacalc/src/app/page.tsx)): topbar `#00579D`, sidebar retrátil com 5 itens individuais (**Compressão**, **Tração**, **Torção**, **Mola Prato** e **Otimização**), temas claro/escuro, layout padronizado de 2 colunas (`lg:col-span-4` entradas + `lg:col-span-8` resultados), sincronização bidirecional `L1`/`L2`/`s1`/`s2`/`h` em Compressão, seletor explícito de empilhamento + simulador automático `Série × Paralelo` (com botão Aplicar) em Mola Prato e otimizador multi-tipo na aba Otimização (`npx tsc --noEmit`: `exit 0`).
  - Núcleo Python ([molas_otimizador.py](file:///d:/VsCode/Molacalc/molas_otimizador.py)): adicionados `CATALOGO_PRATOS_DIN2093`, `otimizar_mola_tracao`, `otimizar_mola_torcao` e `otimizar_mola_prato` preservando compatibilidade com `pytest -v` (16/16 aprovados).

- **Concluído e validado localmente (núcleo Python de referência):**
  - Instalado **Python 3.12.8** (64-bit) com inclusão automática no `PATH` e dependências `numpy`, `scipy`, `matplotlib`, `plotly`, `streamlit`, `reportlab`, `fastapi`, `uvicorn` e `pytest`.
  - Criado e validado o módulo inicial [calculadora_molas.py](file:///d:/VsCode/Molacalc/calculadora_molas.py) sem dependências externas, contendo banco de materiais (`EN 10270-1/2/3`, `Nimonic 90`), verificação de flambagem, tolerâncias DIN 2095 e presets reais:
    - **WEG 10013078446 (Vapor — Nimonic 90):** validado a 20 °C (`R = 24.009 N/mm`, `F2 = 1248.47 N`), 300 °C (`R = 21.972 N/mm`, `F2 = 1142.54 N`) e 500 °C (`R = 20.662 N/mm`, `F2 = 1074.44 N`) — todos aprovados e incondicionalmente estáveis.
    - **TGM BR010101 (Óleo — EN 10270-1 SH, 80 °C):** validado (`R = 12.913 N/mm`, `F2 = 645.66 N`, `tau2 = 529.02 MPa`) — aprovado e incondicionalmente estável.
  - **Núcleo modular ([molas_engine.py](file:///d:/VsCode/Molacalc/molas_engine.py)):**
    - `BANCO_MATERIAIS` compartilhado com 11 materiais (`EN 10270-1/2/3`, `EN 10089`, `EN 12166` CuSn6/CuBe2 e `Nimonic 90`), `E(T)` e `G(T)` (interpolação de curva experimental e fórmula linear EN 13906-1).
    - `CalculadoraMolaCompressao` (EN 13906-1 / DIN 2095 / EN 15800 Tabela 3 & §5.2 / EN 10218-2, incluindo massa em kg, Fator de Segurança `FS`, tolerância de fio `T3`/`T4`/`T5`/`AUTO` com `d_max`, `τc_zul` a frio `0,56·Rm` e a quente Fig. 7 EN 10089, ajuste `E/G` por `Rm` em EN 10270-3, tolerâncias exatas `A_D`, `k_f`, `a_F`, `A_L0`, `A_F1/F2/Fn`, critério de retífica `R/d`, dilatação térmica com folgas `Dh`/`Dd`, carga transversal `FQ`/`sQ`/`RQ`, tensão de impacto `τSt`, dano acumulado Palmgren-Miner, curvas de relaxação 48 h por classe Fig. 9/A.2/A.4, frequência natural `f_e`, envelope de Goodman com shot-peening ISO 26910-1 e alerta de corrosão).
    - `CalculadoraMolaTracao` (EN 13906-2, incluindo pré-tensão `F0` e estimativa de flexão no gancho).
    - `CalculadoraMolaTorcao` (EN 13906-3, rigidez angular e tensão de flexão interna).
    - `CalculadoraMolaPrato` (DIN 2092 / DIN 2093 / EN 16983, empilhamento série/paralelo, tensões no bordo, `SerieMolaPrato` e classificador de curva `h0/t`), além da enumeração `ClasseArameEN10270_2` (`FD`/`TD`/`VD`).
  - **Gráficos e painéis ([molas_plots.py](file:///d:/VsCode/Molacalc/molas_plots.py)):**
    - Curva Força × Deflexão (`F × s`) com marcações de `P1`, `P2`, `sn` e `sc`.
    - Curva de queda do módulo de cisalhamento `G(T)` com ponto de operação destacado.
    - Limite teórico de flambagem (`s/L0` vs. `ν·L0/D`) conforme Figura 6 da EN 13906-1.
    - Diagrama de Goodman (`N = 10^7`) e curvas de relaxação térmica estimada (48 h).
    - Curvas estáticas para **Tração**, **Torção** e **Mola Prato** (para embutir no PDF).
    - Exportação de painel único em PNG (`salvar_relatorio_png`).
  - **Otimização ([molas_otimizador.py](file:///d:/VsCode/Molacalc/molas_otimizador.py)):**
    - Otimização restrita via `scipy.optimize.minimize` (`SLSQP`) para minimizar **massa** ou **tensão** atendendo `F2_alvo` em `s2`, com restrições de índice (`4 ≤ w ≤ 20`), tensão admissível com Fator de Segurança (`FS`), folga mínima e flambagem.
    - Suporte a **bitolas comerciais** (`BITOLAS_COMERCIAIS_MM` e `otimizar_com_bitola_comercial`) com modos `auto`, `mais_proxima` e `acima`, fixando `d` comercial e re-otimizando `(D, n, L0)`.
  - **Gráficos interativos ([molas_plots_plotly.py](file:///d:/VsCode/Molacalc/molas_plots_plotly.py)):**
    - Versões interativas com Plotly com zoom, pan, tooltips detalhados, legendas abaixo do eixo X e contraste ajustado para tema escuro, integradas ao [app_streamlit.py](file:///d:/VsCode/Molacalc/app_streamlit.py):
      - **Compressão:** `plotly_forca_deflexao`, `plotly_modulo_temperatura`, `plotly_limite_flambagem`, `plotly_diagrama_goodman` e `plotly_relaxacao_termica`.
      - **Demais tipos:** `plotly_tracao_forca_curso`, `plotly_torcao_momento_angulo` e `plotly_prato_forca_deflexao`.
  - **Desenho técnico cotado ([molas_desenho.py](file:///d:/VsCode/Molacalc/molas_desenho.py)):**
    - Representações técnicas cotadas em Matplotlib para **Compressão** (`DIN 2095 Fig. 1/2` com diagrama triangular `F × L`, vista de topo 270° e comparativo visual `desenhar_referencia_extremidades` destacando Fig. 1 vs. Fig. 2), **Tração** (`EN 13906-2 / DIN 2097`), **Torção** (`EN 13906-3 / DIN 2088`) e **Mola Prato / Belleville** (`DIN 2092 / DIN 2093`), integradas ao [app_streamlit.py](file:///d:/VsCode/Molacalc/app_streamlit.py) e ao [molas_pdf.py](file:///d:/VsCode/Molacalc/molas_pdf.py).
  - **Interface web interativa ([app_streamlit.py](file:///d:/VsCode/Molacalc/app_streamlit.py)):**
    - Três abas:
      - **Compressão + Gráficos:** interface neutra com seletor de ambiente Óleo/Vapor/Personalizado, processo de fabricação (Frio/Quente), tipo de extremidade (retificada/sem retífica), folgas `Dh`/`Dd`, campo opcional de espiras totais (`nt`), classe de tolerância do fio (`EN 10218-2`), `Rm` mínimo, Fator de Segurança `FS`, resumo de `A_D`, `R/d` e dilatação térmica, desenho técnico cotado, gráficos Plotly e download da ficha técnica em PDF.
      - **Tração / Torção / Prato:** entradas dedicadas (incluindo seletor de Série `DIN 2093 / EN 16983` com `st.info` para Mola Prato), desenho técnico cotado, gráficos Plotly interativos e botões de download da ficha técnica em PDF para cada tipo.
      - **Otimização (SciPy):** campo de `FS`, escolha entre minimizar massa ou tensão, arredondamento para bitola comercial (`auto`/`mais_proxima`/`acima`) com comparativo contínuo × comercial, gráfico Plotly e download da curva otimizada em PNG.
  - **Exportação de ficha técnica em PDF ([molas_pdf.py](file:///d:/VsCode/Molacalc/molas_pdf.py)):**
    - Geração de PDF A4 via ReportLab para **Compressão** (desenho técnico, tabelas completas, tolerâncias `A_L0`/`A_F`, `f_e`, relaxação e 5 gráficos) e para **Tração**, **Torção** e **Mola Prato (Belleville)** (desenho técnico, tabela de parâmetros, parecer e curva de desempenho).
  - **API REST ([api_fastapi.py](file:///d:/VsCode/Molacalc/api_fastapi.py)):**
    - Endpoints `/materiais`, `/calcular/compressao`, `/relatorio/compressao.pdf` e `/otimizar/compressao` com Swagger em `/docs`.
  - **Documentação ([README.md](file:///d:/VsCode/Molacalc/README.md)):**
    - Documentação completa do projeto cobrindo normas de referência, funcionalidades, estrutura dos módulos, instalação, execução (Streamlit, FastAPI e `pytest`) e endpoints da API.
  - **Testes automatizados ([test_molas.py](file:///d:/VsCode/Molacalc/test_molas.py)):**
    - Suíte `pytest` com 16 testes aprovados cobrindo WEG 10013078446 (20/300/500 °C), TGM BR010101 (80 °C), SRC Molas 19161263, 19161145 e 19161144, Tração/Torção/Prato, otimizador SLSQP (contínuo e bitola comercial), tolerâncias `A_D`/`A_F`/`A_L0`, `f_e`/relaxação/Goodman, EN 10218-2/`τc_zul` frio e quente, dilatação térmica, retífica `R/d`, física avançada EN 13906-1 (`FQ`/`τSt`/Palmgren-Miner/shot-peening) e geração de PDF dos 4 tipos de mola.

---

## Como executar localmente

### Interface Next.js (principal)
```bash
npm install
npm run dev
# Acesse http://localhost:3000

# Validação de tipos e testes do motor TypeScript:
npx tsc --noEmit
npm test
```

### Interface Streamlit / Python (referência)
```bash
pip install -r requirements.txt
streamlit run app_streamlit.py
```

---

## Próximos passos / Pendências

- [x] Salvar `molas_engine.py`, `molas_plots.py`, `molas_otimizador.py` e `app_streamlit.py` em `d:/VsCode/Molacalc/`.
- [x] Instalar dependências (`numpy`, `scipy`, `matplotlib`, `streamlit`) e validar a execução de `app_streamlit.py`.
- [x] Adicionar cálculo exato das tolerâncias de força (`A_F`) e comprimento livre (`A_L0`) usando as equações de `k_f` e `a_F` da norma (além de `Q`, `e1` e `e2`).
- [x] Implementar exportação de ficha técnica em PDF (modelo baseado em DIN 2099 / Anexo B) com gráficos e status de aprovação.
- [x] Criar suíte de testes automatizados (`pytest`) cobrindo os presets WEG 10013078446, TGM BR010101 e SRC Molas 19161263.
- [x] Adicionar cálculo de frequência natural de ressonância (`f_e`) e curvas de relaxação térmica / Goodman no relatório.
- [x] Inicializar repositório Git, criar `requirements.txt` e enviar para `https://github.com/edsontomaz/MolaCalc.git`.
