# SugeStock: Asset Intelligence & Predictive Analytics (B3)

[![SugeStock Unified Pipeline](https://github.com/area-41/Sugestock/actions/workflows/daily_trade.yml/badge.svg)](https://github.com/area-41/Sugestock/actions/workflows/daily_trade.yml)

O **SugeStock** é um ecossistema de alta performance desenvolvido para o monitoramento, análise preditiva e reporte automatizado de ativos listados na B3. O sistema integra modelos de **Deep Learning** com fluxos de **MLOps** para fornecer insights técnicos precisos a grupos de investidores, analistas e gestores via Telegram e relatórios estruturados.

Este projeto é mantido sob rigorosos padrões de engenharia de software como parte da especialização em Python Avançado da **UTFPR**.

---

## Funcionalidades Principais

*   **Inteligência Preditiva de Curto Prazo**: Modelos de redes neurais estimam o potencial de valorização dos ativos para os próximos ciclos.
*   **Relatórios Avançados (PDF)**: Geração automática de relatórios profissionais com:
    *   **Performance 12m**: Retorno nominal detalhado.
    *   **Alpha vs IBOV**: Cálculo de performance relativa contra o benchmark brasileiro.
    *   **Monitor de Proventos**: Histórico consolidado de Dividendos e JCP.
*   **Visualização Técnica de Alta Fidelidade**: Gráficos dinâmicos incluindo Bandas de Bollinger, Médias Móveis (50 e 200 períodos) e volume.
*   **Comunicação Automatizada**: Envio de alertas e dashboards diretamente para grupos de investidores via Telegram.

---

## Arquitetura e Stack Tecnológica

### Engine de Inteligência Artificial
*   **Deep Learning (LSTM)**: Redes Neurais Recorrentes com 100 unidades, otimizadas para captar dependências temporais em séries financeiras complexas.
*   **Robustez Estatística (Huber Loss)**: Função de perda projetada para tratar a volatilidade extrema e ruídos do mercado de capitais.
*   **Feature Engineering**: Processamento de sinais OHLC, RSI, volatilidade e indicadores de exaustão de preço.

### Engenharia de MLOps
*   **Gerenciamento com [UV]**: Utilização do gerenciador **UV** para garantir ambientes determinísticos e instalações ultrarrápidas via `uv.lock`.
*   **Pipeline CI/CD**: Automação via GitHub Actions para treinamento, inferência e reporte sincronizados com o pregão da B3.
*   **Sincronização de Dados**: Ajuste automático para o fuso horário `America/Sao_Paulo` (Timezone-aware).

| Tecnologia | Finalidade |
| :--- | :--- |
| **Python 3.10+** | Linguagem base do ecossistema. |
| **TensorFlow** | Framework para construção e execução das redes neurais. |
| **yfinance** | Ingestão de dados em tempo real da API Yahoo Finance. |
| **pandas/numpy** | Manipulação e processamento de grandes volumes de dados. |
| **matplotlib/fpdf** | Geração de dashboards visuais e documentos PDF customizados. |

---

## Estrutura do Projeto

```text
📂 sugestock
├── 📂 .github/workflows      # Automação do pipeline (Actions)
├── 📂 src/                   # Core: Engine de IA e processamento principal
├── 📂 modelos/               # Repositório de modelos (.keras) e scalers (.pkl)
├── 📂 legado_files/          # Scripts antigos e ferramentas de apoio
├── 📂 relatorios/            # PDFs e dashboards gerados
├── 📄 pyproject.toml         # Metadados e dependências (UV)
├── 📄 uv.lock                # Trava de versões para reprodutibilidade
└── 📄 historico_previsoes.csv # Base histórica para feedback de performance
```

---

## Instalação e Uso

Este projeto utiliza o **UV** para máxima eficiência. Caso não o tenha instalado, utilize: `curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh`

1. **Clonar o repositório**:

   ```bash
   git clone https://github.com/area-41/sugestock.git
   cd sugestock
 
   ```

2. **Instalar dependências e criar ambiente**:
   
   ```bash
   uv sync
   ```

3. **Executar o Pipeline de Inteligência**:
   
   ```bash
   uv run src/main.py
   ```

---

## ⚠️ Disclaimer

**Este projeto tem fins estritamente educacionais e de auxílio analítico.** Investimentos em renda variável envolvem riscos significativos. As previsões geradas pelo SugeStock são baseadas em dados históricos e modelos matemáticos que não garantem retornos futuros. O sistema não deve ser utilizado como única fonte para tomada de decisão financeira.

---
**Desenvolvido por Victor Marques**  
*Inteligência aplicada ao mercado de capitais.*
```
---
**Nota Técnica:** Ambiente gerenciado via UV e validado por pipeline de CI/CD.
