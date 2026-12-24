# Molacalc

Sistema modular em Python para **cálculo, análise, desenho técnico cotado, exportação de fichas técnicas em PDF e otimização** de molas industriais — com suporte a ambientes de **óleo** e **vapor / alta temperatura**.

---

## Normas e Referências Técnicas

| Escopo | Normas de referência |
| :--- | :--- |
| **Compressão** | EN 13906-1:2013, DIN 2095, EN 15800 (Anexo A) |
| **Tração** | EN 13906-2, DIN 2097 |
| **Torção** | EN 13906-3, DIN 2088 |
| **Mola Prato (Belleville)** | DIN 2092, DIN 2093 / EN 16983 |
| **Materiais e Arames** | EN 10270-1, EN 10270-2 (`FD`/`TD`/`VD`), EN 10270-3, EN 10089, EN 12166, DIN 2089 |
| **Tolerância de Fio** | EN 10218-2:2012 (`T3`, `T4`, `T5` e seleção automática EN 10270-2 §6.8.1) |

---

## Principais Funcionalidades

- **4 tipos de mola:**
  - **Compressão:** constante `R`, fatores de correção de tensão (Bergsträsser e Wahl), comprimento sólido `Lc` com `d_max` (EN 10218-2), folga mínima `Sa`, `ΔDe` em bloco, massa estimada, verificação de flambagem (EN 13906-1 Fig. 6), Fator de Segurança (`FS`), `τc_zul = 0,56·Rm`, tolerâncias exatas DIN 2095 / EN 15800 (`k_f`, `a_F`, `A_L0`, `A_F1`, `A_F2`, `A_Fn`, `e1`, `e2`), frequência natural `f_e`, relaxação térmica estimada (48 h) e diagrama de Goodman (`N = 10⁷`).
  - **Tração:** taxa `R`, pré-tensão `F0`, `Fmax`, `Lmax`, tensão de cisalhamento corrigida e estimativa de flexão no gancho.
  - **Torção:** rigidez angular (`N·mm/°`), momento `M`, força no braço, tensão de flexão corrigida (`k_i`) e redução de diâmetro interno sob carga.
  - **Mola Prato (Belleville):** curva não linear DIN 2092, empilhamento série/paralelo, tensões nos bordos superior/inferior, seletor de Série (`DIN 2093 / EN 16983`) e classificação automática de `h0/t`.
- **Banco com 11 materiais:** `EN 10270-1 (SH/DH)`, `EN 10270-2 (VD)`, `EN 10089`, aços inoxidáveis `EN 10270-3` (`1.4310`, `1.4401`, `1.4462`, `1.4539`, `1.4568`), ligas de cobre `EN 12166` (`CuSn6`, `CuBe2`) e `Nimonic 90` com curva experimental `G(T)` até 500 °C.
- **Desenhos técnicos cotados:** geração automática em Matplotlib para os 4 tipos de mola (incluindo diagrama triangular `F × L` e vista de topo com apoio 270° para compressão).
- **Gráficos interativos (Plotly):** zoom, pan, tooltips detalhados e download rápido na interface web para todos os tipos de mola.
- **Fichas técnicas em PDF (A4):** exportação via ReportLab para **Compressão**, **Tração**, **Torção** e **Mola Prato**, contendo desenho técnico, tabelas de parâmetros/tolerâncias, parecer de verificação e gráficos de desempenho.
- **Otimização restrita (SciPy SLSQP):** minimiza **massa** ou **tensão** atendendo `F2_alvo` em `s2` com Fator de Segurança (`FS`), folga mínima, índice `4 ≤ w ≤ 20`, flambagem e **arredondamento automático para bitolas comerciais** (`BITOLAS_COMERCIAIS_MM`) com re-otimização de `(D, n, L0)`.
- **Interface Web (Streamlit) + API REST (FastAPI):** uso direto no navegador ou integração via HTTP/JSON com documentação Swagger (`/docs`).

---

## Estrutura do Projeto

| Arquivo | Descrição |
| :--- | :--- |
| `molas_engine.py` | Núcleo de cálculo, banco de 11 materiais e enumerações normativas |
| `molas_desenho.py` | Desenhos técnicos cotados (Compressão, Tração, Torção e Prato) |
| `molas_plots_plotly.py` | Gráficos interativos em Plotly para a interface web |
| `molas_plots.py` | Gráficos estáticos em Matplotlib para embutir nos PDFs e painéis PNG |
| `molas_pdf.py` | Gerador de fichas técnicas A4 em PDF (ReportLab) para os 4 tipos de mola |
| `molas_otimizador.py` | Otimizador contínuo e com bitolas comerciais via `scipy.optimize` (SLSQP) |
| `app_streamlit.py` | Interface web interativa com 3 abas |
| `api_fastapi.py` | API REST com FastAPI e Swagger (`/docs`) |
| `calculadora_molas.py` | Script CLI standalone inicial (sem dependências externas) |
| `test_molas.py` | Suíte de testes automatizados (`pytest`) |
| `requirements.txt` | Dependências do projeto |

---

## Instalação

Requer **Python 3.10+** (validado em Python 3.12.8).

```bash
git clone https://github.com/edsontomaz/MolaCalc.git
cd MolaCalc
pip install -r requirements.txt
```

---

## Como Executar

### 1. Interface Web (Streamlit)
```bash
streamlit run app_streamlit.py
```
Acesse no navegador: `http://localhost:8501`

### 2. API REST (FastAPI + Swagger)
```bash
uvicorn api_fastapi:app --reload
```
Documentação interativa (Swagger UI): `http://127.0.0.1:8000/docs`

Endpoints disponíveis:
- `GET /materiais` — lista os materiais cadastrados e propriedades básicas
- `POST /calcular/compressao` — executa o cálculo completo em JSON
- `POST /relatorio/compressao.pdf` — retorna a ficha técnica A4 em PDF
- `POST /otimizar/compressao` — executa a otimização SLSQP

### 3. Testes Automatizados
```bash
pytest -v
```
A suíte valida os casos de regressão técnica, cálculos dos 4 tipos de mola, tolerâncias DIN 2095 / EN 15800 e EN 10218-2, frequência natural, relaxação, Goodman, otimizador (contínuo e com bitola comercial) e geração de PDF.
