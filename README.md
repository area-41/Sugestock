# 📈 SugeStock: Inteligência Quantitativa e Preditiva
[![Ações Predictor Daily](https://github.com/area-41/Sugestock/actions/workflows/daily_trade.yml/badge.svg)](https://github.com/area-41/Sugestock/actions/workflows/daily_trade.yml)

### Algoritmo de previsão de preços de Ações da Bolsa

O SugeStock é um ecossistema de análise de investimentos que combina Modelagem Preditiva (LSTM/Deep Learning) com Análise Técnica Avançada e Relatórios Executivos em PDF. O projeto visa transformar dados brutos do mercado financeiro em insights acionáveis, focando em rentabilidade absoluta, relativa e fluxo de proventos.

### Funcionalidades Principais
- Análise Preditiva de Curto Prazo: Utiliza modelos de redes neurais para estimar o potencial de valorização dos ativos para a próxima semana.
- Relatórios Integrados em PDF: Geração automática de relatórios profissionais com design limpo, incluindo:
  - Performance 12m: Retorno nominal detalhado.
  - Alpha vs IBOV: Cálculo de performance relativa contra o benchmark brasileiro.
  - Monitor de Proventos: Histórico de Dividendos e JCP consolidados.

- Visualização Técnica Customizada: Gráficos dinâmicos com Bandas de Bollinger, Médias Móveis (50 e 200 períodos) e volume.
- Dashboard de Potencial: Gráfico de barras comparativo para tomada de decisão rápida baseada em score de IA.

### Stack Tecnológica
- Linguagem: Python 3.10+
- Dados Financeiros: yfinance (Integração direta com Yahoo Finance API).
- Processamento de Dados: pandas, numpy.
- Cálculos Estatísticos: pytz para normalização de timezones e scipy para volatilidade.
- Visualização: matplotlib (gráficos de alta fidelidade sem bordas e com transparência).
- Geração de Documentos: fpdf (estruturação de relatórios PDF customizados).

### Detalhes Técnicos e Estatísticos
1. Indicadores de Performance
   O SugeStock não olha apenas para o preço, mas para a eficiência do capital:
   - Rentabilidade Absoluta: $R_a = \frac{P_{atual} - P_{inicial}}{P_{inicial}} \times 100$
   - Alpha (Excesso de Retorno): Calculado pela diferença aritmética entre o retorno do ativo e o fechamento do Ibovespa no mesmo período.
2. Análise Técnica (Overlay)
   - Bandas de Bollinger: Calculadas com desvio padrão de 2 ($\sigma = 2$) sobre uma média móvel simples de 20 dias, identificando zonas de exaustão de preço.
   - Médias Móveis (Golden/Death Cross): Monitoramento do cruzamento da MM50 sobre a MM200 para identificação de tendências estruturais.
3. Pipeline de Dados
   - Ingestão: Coleta de dados OHLC (Open, High, Low, Close) e histórico de dividendos.
   - Sincronização: Ajuste automático para o fuso horário America/Sao_Paulo (Timezone-aware) para evitar erros de comparação em datas de corte de proventos.
   - Persistência: Armazenamento de logs de previsão em historico_previsoes.csv para treinamento contínuo do modelo.
  
### Instalação e Uso
1. Clonar o repositório:
   
        git clone https://github.com/seu-usuario/sugestock.git

2. Instalar dependências:
   
       pip install -r requirements.txt
   
3. Gerar Relatório Estratégico:
   
       python relatorio_avancado.py

### Estrutura do Projeto

📂 sugestock

    ├── 📄 main.py                # Engine de processamento e IA
    ├── 📄 relatorio_avancado.py   # Gerador de PDF e visualização gráfica
    ├── 📄 historico_previsoes.csv # Base de dados de previsões
    ├── 📂 modelos                # Modelos treinados
    ├── 📂 relatorios             # PDFs gerados
    └── 📄 README.md              # Documentação do projeto


## ⚠️ Disclaimer

#### *Este projeto tem fins estritamente educacionais e de auxílio analítico. Investimentos em renda variável envolvem riscos. O SugeStock não garante retornos futuros e não deve ser utilizado como única fonte para tomada de decisão financeira.*


Desenvolvido por Victor Marques

Inteligência aplicada ao mercado de capitais.
