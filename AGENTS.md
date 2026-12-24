# AGENTS.md — molacalc
## Registro de modificações
##
REGRA PERMANENTE: toda modificação concluída no projeto deve ganhar aqui uma linha — `- AAAA-MM-DD — o quê — commit/branch — validação`, com uma linha em branco entre registros. Entradas mais novas no topo. Manter cada entrada em uma linha; a seção "Estado em" abaixo pode ser removida quando ficar redundante ao registro.

- 2026-12-23 — Adição de .gitignore e requirements.txt, commit inicial e envio do projeto para o repositório remoto GitHub (edsontomaz/MolaCalc) — main — git push -u origin main

- 2026-12-23 — Neutralização da interface no app_streamlit.py (seletor de ambiente Óleo/Vapor/Personalizado e campo livre de projeto no lugar de presets de clientes) e ajuste da norma do NIMONIC_90 em molas_engine.py — sem-git — py_compile + pytest -v (8 passed in 3.00s)

- 2026-12-23 — Instalação do Plotly, criação de molas_plots_plotly.py (gráficos interativos F×s, G(T) e flambagem) e integração no app_streamlit.py mantendo Matplotlib para PDF e PNG — sem-git — smoke test Plotly + py_compile + pytest -v (8 passed in 4.63s)

- 2026-12-23 — Adição de molas_pdf.py (ficha técnica A4 em ReportLab + botão de download no app_streamlit.py), api_fastapi.py (API REST com Swagger) e test_molas.py (suíte pytest com correção do valor esperado de R em N/mm para SRC Molas 19161263), além da instalação de reportlab, pytest, fastapi e uvicorn — sem-git — pytest -v (8 passed in 4.62s)

- 2026-12-23 — Atualização de Andamento.md com roadmap técnico detalhado e checklist de próximos passos (DIN 2099 PDF, tolerâncias A_F/A_L0, pytest, ressonância/Goodman e Git) — sem-git — revisão do arquivo Markdown

- 2026-12-23 — Evolução modular do projeto em 4 arquivos (molas_engine.py, molas_plots.py, molas_otimizador.py e app_streamlit.py) e instalação das dependências numpy, scipy, matplotlib e streamlit — sem-git — smoke test completo dos 4 tipos de mola, 3 gráficos, otimização SLSQP e py_compile de app_streamlit.py (exit 0)

- 2026-12-23 — Instalação do Python 3.12.8 no ambiente e validação da execução de calculadora_molas.py (presets WEG 20/300/500 °C e TGM 80 °C aprovados) — sem-git — python calculadora_molas.py (exit 0)

- 2026-12-23 — Criação da implementação inicial do motor de cálculo de molas de compressão em calculadora_molas.py (EN 13906-1:2013, DIN 2095 e presets WEG Nimonic 90 / TGM EN 10270-SH) — sem-git — execução pendente (Python não encontrado no PATH)
