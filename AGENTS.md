# AGENTS.md — molacalc
## Registro de modificações
##
REGRA PERMANENTE: toda modificação concluída no projeto deve ganhar aqui uma linha — `- AAAA-MM-DD — o quê — commit/branch — validação`, com uma linha em branco entre registros. Entradas mais novas no topo. Manter cada entrada em uma linha; a seção "Estado em" abaixo pode ser removida quando ficar redundante ao registro.

- 2026-12-27 — Expansão do dicionário HELP_CAMPOS e aplicação dos tooltips FieldHelp (?) em todos os campos das abas Tração, Torção, Mola Prato e Otimização em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-27 — Adição do componente FieldHelp (? com tooltip acessível via hover/foco/clique e Esc) e prop help opcional em NumField com dicionário HELP_CAMPOS em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-27 — Extensão do bloqueio térmico, alerta de baixa temperatura e troca rápida de materiais compatíveis (AlertaTermicoCard) para as abas Tração, Torção, Mola Prato e Otimização (com travamento do botão Executar Otimização) em src/app/page.tsx — main — npx tsc --noEmit + npm test

- 2026-12-27 — Padronização da entrada de temperatura com slider range (20 a 550 °C, step 5) nas abas Tração, Torção, Mola Prato e Otimização igual à aba Compressão em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-27 — Adição de bloqueio térmico (tempC > tempMaxC), alerta de baixa temperatura (< -30 °C, EN 13906-1 §6.4), alerta de ambiente Óleo > 150 °C, sugestão/troca rápida de materiais compatíveis e bloqueio do FS real em src/lib/springs/materials.ts, src/lib/springs/engine.ts e src/app/page.tsx — main — npx tsc --noEmit + npm test

- 2026-12-27 — Remoção do subtítulo "EN 13906 • DIN 2095 / EN 15800" ao lado do logo na topbar em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-27 — Substituição do texto "MolaCalc" na topbar pelo logo /logo-ELASTIX-br.png em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-27 — Adição do modo de otimização por 2 pontos (Pré-carga F1, Força final F2 e Curso h, EN 13906-1 §5) com resumo L1/L2/s1/s2/h/τkh e botão Aplicar na aba Compressão em src/lib/springs/optimizer.ts e src/app/page.tsx — main — npx tsc --noEmit + npm test

- 2026-12-26 — Separação visual entre Status de Dimensionamento (sempre visível: Crítico / Ressalva Normativa / Aprovado) e Premissas Preliminares de Projeto (recolhido em <details>) na aba Compressão em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-26 — Limpeza de texto acidental na REGRA PERMANENTE de AGENTS.md e atualização da contagem de testes (8/8) em Andamento.md — main — revisão direta

- 2026-12-26 — Adição do material SAE_5160 (ASTM A29/A29M-20 / A322 / A304-11 ref. EN 10089) em src/lib/springs/materials.ts e molas_engine.py — main — npx tsc --noEmit + npm test + pytest -v

- 2026-12-26 — Atualização de Andamento.md unificando as entregas de 2026-12-26 e adicionando o bloco de execução local do Next.js (npm run dev, tsc e npm test) — correcao-validacao-molas — revisão direta

- 2026-12-26 — Adição de resolverToleranciaFio (EN 10218-2 / DIN 2076 C / manual), verificarTensoesSeparadas (estático/dinâmico/bloco) e severidade separada de alertas de curso (sn amarelo vs. sc vermelho) em src/lib/springs/engine.ts e src/app/page.tsx — projeto-next — npx tsc --noEmit + npm test

- 2026-12-26 — Adição das tabelas dinâmicas por temperatura (F1/F2/Fn/Fbl~ com tolerâncias e G/τi/τikn/C) com break-inside-avoid na aba Compressão em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-26 — Correção visual de sobreposição dos rótulos F2/sn no SVG de compressão e formatação inteira do eixo X/tooltip em G(T) em src/components/SpringDrawingSvg.tsx e src/components/SpringCharts.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-26 — Correção do curso de operação para s_op = s1 + h (alerta crítico de bloco sc/Lbl) e inclusão de overrides opcionais d_max e Sa manuais (DIN 2089 / desenhos legados) em src/lib/springs/engine.ts e src/app/page.tsx — projeto-next — npx tsc --noEmit + npm test

- 2026-12-26 — Exibição explícita de Ln (comp. mín. admissível) e Lbl / Lc (comp. sólido/bloco) nos KPIs de Compressão e no desenho técnico SVG em src/app/page.tsx e src/components/SpringDrawingSvg.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-26 — Adição do campo independente "Curso de operação h [mm]" (s_op = s2 + h, L_op, F_op, τk_op e alerta de excesso sobre sn) na aba Compressão em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-26 — Renomeação dos rótulos "Curso h [mm] (s2 - s1)" para "Curso [mm] (s2 - s1)" e "Curso útil h (s2 - s1)" para "Curso (s2 - s1)" em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-26 — Alinhamento dos motores Python/TypeScript: dano por espectro, material inválido, avisos de dados insuficientes, separação do limite em bloco, resultado preliminar e testes — correcao-validacao-molas — Node 8 testes, unittest 3 testes, PDF e compileall; build Next.js pendente por dependências indisponíveis

- 2026-12-25 — Adaptação do Desenho Técnico SVG da Mola Prato (DiscSpringDrawingSvg) ao modo escuro (fundo transparente/slate-950 e contraste ajustado, preservando fundo branco apenas no download .svg) em src/components/SpringDrawingSvg.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-25 — Atualização de Andamento.md consolidando todas as entregas da branch projeto-next (desenhos SVG e gráficos Recharts dos 4 tipos, empilhamento dinâmico e simulador de Mola Prato, menu separado, layout de 2 colunas e otimizadores TS/Python para os 4 tipos) — projeto-next — revisão direta

- 2026-12-25 — Adição de CATALOGO_PRATOS_DIN2093, otimizar_mola_tracao, otimizar_mola_torcao e otimizar_mola_prato em molas_otimizador.py preservando compatibilidade com otimizar_mola_compressao e otimizar_com_bitola_comercial — projeto-next — python molas_otimizador.py + pytest -v

- 2026-12-25 — Adição dos otimizadores de Tração (EN 13906-2), Torção (EN 13906-3) e Mola Prato (catálogo DIN 2093 + ranking Série×Paralelo) em src/lib/springs/optimizer.ts e integração com seletor de tipo na aba Otimização em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-25 — Padronização do layout de 2 colunas da Mola de Compressão (painel lateral de entradas lg:col-span-4 + área de resultados/status/KPIs/desenho/gráfico lg:col-span-8) nas abas Tração, Torção, Mola Prato e Otimização em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-25 — Separação das opções Tração, Torção e Mola Prato em itens individuais no menu lateral (sidebar) e títulos dedicados em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-24 — Limpeza de conteúdo acidental no .gitignore e inclusão de *.tsbuildinfo entre os artefatos ignorados — projeto-next — revisão do diff + git status

- 2026-12-24 — Adição do seletor explícito de empilhamento (Único/Série/Paralelo/Misto), desenho vetorial SVG dinâmico da pilha real com download (.svg) e simulador automático de combinações Série × Paralelo (com botão Aplicar) para Mola Prato em src/components/SpringDrawingSvg.tsx e src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-24 — Padronização de altura (h-9) dos controles da aba Tração/Torção/Prato e adição dos desenhos técnicos cotados SVG (TensionDrawingSvg, TorsionDrawingSvg, DiscSpringDrawingSvg), gráficos Recharts (TensionChart, TorsionChart, DiscSpringChart) e cards KPI em src/components/SpringDrawingSvg.tsx, src/components/SpringCharts.tsx e src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-24 — Alinhamento vertical (items-end) do campo Temperatura T [°C] com os botões e seletor de material na aba Tração/Torção/Prato em src/app/page.tsx — projeto-next — npx tsc --noEmit (exit 0)

- 2026-12-24 — Adição do campo editável Curso h [mm] (s2 - s1) sincronizado automaticamente com s2 e L2 (s2 = s1 + h) em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-24 — Adição do card KPI explícito de Curso útil h (s2 - s1) com limite sn na aba Compressão em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-24 — Adição dos inputs L1 e L2 com sincronização bidirecional automática com s1 e s2 (s1 = L0 - L1, s2 = L0 - L2) em src/app/page.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-24 — Adição das cotas verticais s1 e s2 (e linha F1/L1/s1) no Desenho Técnico Cotado SVG em src/components/SpringDrawingSvg.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-24 — Renomeação do rótulo "FS alvo" para "Fator de Segurança (FS)" em src/app/page.tsx — main — revisão direta

- 2026-12-24 — Renomeação do rótulo "nt (0=auto)" para "Espiras Totais nt (0=auto)" em src/app/page.tsx — main — revisão direta

- 2026-12-24 — Renomeação do rótulo "Espiras n" para "Espiras Ativas n" em src/app/page.tsx — main — revisão direta (4 ocorrências)

- 2026-12-24 — Melhoria no componente NumField em src/app/page.tsx para limpar automaticamente o "0" ao focar/digitar e permitir edição sem zero à esquerda — main — npx tsc --noEmit (exit 0)

- 2026-12-24 — Correção de visibilidade e contraste de todos os selects, inputs, botões, avisos e cards no tema claro (Light) em src/app/page.tsx e src/components/SpringDrawingSvg.tsx — main — npx tsc --noEmit (exit 0)

- 2026-12-24 — Adequação visual da interface Next.js ao padrão Turbimax-v4 (Topbar sólida #00579D, Sidebar retrátil, PageLayout claro/escuro com alternador de tema e correção de espaçamento no SVG de compressão) — main — npm run build (exit 0)

- 2026-12-24 — Migração para Arquitetura Unificada 100% Next.js 16 + React 19 + TypeScript + Tailwind CSS 4 via npm público (.npmrc sem Nexus), com motor completo em src/lib/springs/, desenhos SVG (SpringDrawingSvg.tsx), gráficos Recharts (SpringCharts.tsx), interface 3 abas (src/app/page.tsx) e testes Node — main — npm test (5 passed) + npm run build (exit 0)

- 2026-12-23 — Adição do teste de regressão test_src_molas_19161144 em test_molas.py (conversão kgf/kgf·mm⁻² → N/MPa e comparação de R, P1, P2, τk e Lc) — main — pytest -v (16 passed in 6.93s)

- 2026-12-23 — Adição de desenhar_referencia_extremidades (comparativo visual Fig. 1 retificada vs. Fig. 2 sem retífica com destaque na seleção e fórmulas de Lc) em molas_desenho.py e exibição abaixo do seletor de extremidade em app_streamlit.py — main — smoke test Ref extremidades OK + py_compile

- 2026-12-23 — Implementação das verificações físicas EN 13906-1:2013 (carga transversal FQ/sQ/RQ, tensão de impacto τSt, dano acumulado Palmgren-Miner, curvas de relaxação por classe Fig. 9/A.2/A.4, shot-peening ISO 26910-1 e alerta de corrosão) em molas_engine.py, app_streamlit.py, molas_pdf.py e test_molas.py — main — py_compile + pytest -v (15 passed in 11.10s)

- 2026-12-23 — Implementação de tolerância de diâmetro A_D (EN 15800 Tabela 3), dilatação térmica linear com verificação de folgas Dh/Dd, critério de retífica R/d (EN 15800 §5.2), τc_zul a quente (EN 13906-1 Fig. 7) e ajuste E/G por Rm em EN 10270-3 em molas_engine.py, app_streamlit.py, molas_pdf.py e test_molas.py — main — py_compile + pytest -v (14 passed in 8.96s)

- 2026-12-23 — Criação do README.md completo documentando normas, funcionalidades, estrutura dos módulos, instalação, execução (Streamlit/FastAPI/pytest) e endpoints — main — revisão do arquivo Markdown

- 2026-12-23 — Adição da otimização com bitolas comerciais (BITOLAS_COMERCIAIS_MM e otimizar_com_bitola_comercial com re-otimização de D, n e L0 e inicialização analítica SLSQP) em molas_otimizador.py, controles na aba 3 do app_streamlit.py e teste em test_molas.py — main — py_compile + pytest -v (13 passed in 6.57s)

- 2026-12-23 — Consolidação completa de Andamento.md espelhando todo o histórico do AGENTS.md (11 materiais, desenhos cotados, Goodman/relaxação/f_e, EN 10218-2, PDFs e gráficos Plotly dos 4 tipos de mola) — main — revisão do arquivo Markdown

- 2026-12-23 — Implementação de tolerância de fio EN 10218-2 (ClasseToleranciaFio T3/T4/T5/AUTO, d_max) e τc_zul = 0,56·Rm em molas_engine.py, além de gráficos Plotly/Matplotlib e fichas técnicas PDF para Tração, Torção e Mola Prato em molas_plots_plotly.py, molas_plots.py, molas_pdf.py, app_streamlit.py e test_molas.py — main — smoke test Plotly 3 tipos + py_compile + pytest -v (12 passed in 9.98s)

- 2026-12-23 — Adição do campo opcional de espiras totais nt (com cálculo automático quando 0) e exibição de n e nt no resumo da aba de Compressão em app_streamlit.py — main — py_compile app_streamlit.py (exit 0)

- 2026-12-23 — Correção de sobreposição entre títulos e legendas nos gráficos Plotly (molas_plots_plotly.py) movendo legendas para abaixo do eixo X e melhorando contraste em tema escuro — main — smoke test Layout Plotly OK

- 2026-12-23 — Implementação das tolerâncias exatas DIN 2095 / EN 15800 (k_f, a_F, A_L0, A_F1/F2/Fn), frequência natural f_e, relaxação térmica 48 h e diagrama de Goodman (N=10^7) em molas_engine.py, molas_plots.py, molas_plots_plotly.py, molas_pdf.py, app_streamlit.py e test_molas.py — main — smoke test Plotly + py_compile + pytest -v (10 passed in 6.42s)

- 2026-12-23 — Ajuste de rótulos DIN 2095 para "Grau DIN 2095" (com tooltip) em app_streamlit.py e "Fator de grau (Q)" em molas_pdf.py — main — py_compile + pytest -v (9 passed)

- 2026-12-23 — Adição de ClasseArameEN10270_2, SerieMolaPrato e classificador de curva h0/t em CalculadoraMolaPrato (molas_engine.py) e seletor de Série DIN 2093 / EN 16983 com st.info no app_streamlit.py — main — smoke test Prato + py_compile + pytest -v (9 passed in 3.62s)

- 2026-12-23 — Criação de molas_desenho.py (desenhos técnicos cotados DIN 2095, EN 13906-2/3 e DIN 2092/2093 para Compressão, Tração, Torção e Prato) e integração no app_streamlit.py e molas_pdf.py — main — smoke test 4 desenhos + py_compile + pytest -v (9 passed in 4.20s)

- 2026-12-23 — Ampliação do BANCO_MATERIAIS em molas_engine.py (+6 materiais EN 10089, EN 10270-3 e EN 12166) e adição do teste de regressão SRC Molas 19161145 em test_molas.py — main — pytest -v (9 passed in 3.76s)

- 2026-12-23 — Adição do campo Fator de Segurança (FS) no motor de cálculo (molas_engine.py), no otimizador SLSQP (molas_otimizador.py) e nas abas de Compressão e Otimização do app_streamlit.py — main — smoke test FS=1.25 + py_compile + pytest -v (8 passed in 3.37s)

- 2026-12-23 — Adição de .gitignore e requirements.txt, commit inicial e envio do projeto para o repositório remoto GitHub (edsontomaz/MolaCalc) — main — git push -u origin main

- 2026-12-23 — Neutralização da interface no app_streamlit.py (seletor de ambiente Óleo/Vapor/Personalizado e campo livre de projeto no lugar de presets de clientes) e ajuste da norma do NIMONIC_90 em molas_engine.py — sem-git — py_compile + pytest -v (8 passed in 3.00s)

- 2026-12-23 — Instalação do Plotly, criação de molas_plots_plotly.py (gráficos interativos F×s, G(T) e flambagem) e integração no app_streamlit.py mantendo Matplotlib para PDF e PNG — sem-git — smoke test Plotly + py_compile + pytest -v (8 passed in 4.63s)

- 2026-12-23 — Adição de molas_pdf.py (ficha técnica A4 em ReportLab + botão de download no app_streamlit.py), api_fastapi.py (API REST com Swagger) e test_molas.py (suíte pytest com correção do valor esperado de R em N/mm para SRC Molas 19161263), além da instalação de reportlab, pytest, fastapi e uvicorn — sem-git — pytest -v (8 passed in 4.62s)

- 2026-12-23 — Atualização de Andamento.md com roadmap técnico detalhado e checklist de próximos passos (DIN 2099 PDF, tolerâncias A_F/A_L0, pytest, ressonância/Goodman e Git) — sem-git — revisão do arquivo Markdown

- 2026-12-23 — Evolução modular do projeto em 4 arquivos (molas_engine.py, molas_plots.py, molas_otimizador.py e app_streamlit.py) e instalação das dependências numpy, scipy, matplotlib e streamlit — sem-git — smoke test completo dos 4 tipos de mola, 3 gráficos, otimização SLSQP e py_compile de app_streamlit.py (exit 0)

- 2026-12-23 — Instalação do Python 3.12.8 no ambiente e validação da execução de calculadora_molas.py (presets WEG 20/300/500 °C e TGM 80 °C aprovados) — sem-git — python calculadora_molas.py (exit 0)

- 2026-12-23 — Criação da implementação inicial do motor de cálculo de molas de compressão em calculadora_molas.py (EN 13906-1:2013, DIN 2095 e presets WEG Nimonic 90 / TGM EN 10270-SH) — sem-git — execução pendente (Python não encontrado no PATH)
