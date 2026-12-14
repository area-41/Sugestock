# SugeStock 

### Análise preditiva e reporte automatizado de ativos B3

![AI](https://img.shields.io/badge/ai-assistida-blue) ![Maturidade MLOps](https://img.shields.io/badge/mlops-produção-green)
[![SugeStock Unified Pipeline](https://github.com/area-41/Sugestock/actions/workflows/daily_trade.yml/badge.svg)](https://github.com/area-41/Sugestock/actions/workflows/daily_trade.yml) [![SugeStock Unified Pipeline DEV](https://github.com/area-41/Sugestock/actions/workflows/main.yml/badge.svg)](https://github.com/area-41/Sugestock/actions/workflows/main.yml)

O **SugeStock** é um ecossistema de alta performance desenvolvido para o monitoramento, análise preditiva e reporte automatizado de ativos listados na B3. O sistema integra modelos de **Deep Learning** com fluxos modernos de **MLOps** para fornecer insights técnicos precisos via Telegram e relatórios estruturados.

Imagem do Telegram com análise diária:

<img width="216" height="444" alt="Screenshot_20261214_Telegram" src="https://github.com/user-attachments/assets/b1eec2cc-bbbc-4d2f-9de3-b49be5dc01b9" />

- [ ] Consertar o envio diário de e-mail
- [ ] Alterar o yfinance pelo Alpha Vantage

## Funcionalidades Principais

* **Inteligência Preditiva de Curto Prazo**: Redes neurais baseadas em ONNX Runtime estimam o potencial de valorização dos ativos.
* **Visualização Técnica de Alta Fidelidade**: Geração e atualização diária do gráfico dinâmico (`dashboard_investimento.png`) incluindo Bandas de Bollinger, Médias Móveis (50 e 200 períodos) e volume.
* **Relatórios Avançados (PDF)**: Geração automática de relatórios com retorno nominal, Alpha vs IBOV e monitor de proventos (Dividendos e JCP).
* **Comunicação Automatizada**: Envio de alertas e dashboards diretamente para grupos de investidores via Telegram.

## Arquitetura e Stack Tecnológica

O grande diferencial de engenharia do SugeStock é a sua **arquitetura híbrida de execução** (Lightweight Inference):
* **Treinamento Semanal (Heavy)**: O pipeline principal utiliza **TensorFlow (LSTM)** com função de perda *Huber Loss* para treinar os modelos contra ruídos do mercado, convertendo-os imediatamente para o formato `.onnx`.
* **Inferência Diária (Ultra-Light)**: De segunda a sexta, o pipeline roda de forma ultra-leve **sem sequer importar o TensorFlow**, utilizando apenas `onnxruntime` e `yfinance`. Isso elimina *memory leaks* e reduz drasticamente o tempo de resposta.

## Alguns detalhes da Estrutura do Projeto

      📂 sugestock
      ├── 📂 .github/workflows      # CI/CD: Esteiras automatizadas de treino e inferência diária
      ├── 📂 models/                # Repositório persistido de arquivos (.onnx) e scalers (.pkl)
      ├── 📂 relatorios/            # PDFs consolidados e artefatos de saída
      ├── 📂 src/                   # Diretório raiz do código de produção
      │   ├── 📂 sugestock.egg-info/ # Meta-informações geradas para o empacotamento do ecossistema
      │   │   ├── 📄 dependency_links.txt
      │   │   ├── 📄 entry_points.txt
      │   │   ├── 📄 PKG-INFO
      │   │   ├── 📄 requires.txt
      │   │   ├── 📄 SOURCES.txt
      │   │   └── 📄 top_level.txt
      │   └── 📂 sugestock_modulo/  # Core: Pacote modular do ecossistema de inteligência e predição
      │       ├── 📄 __init__.py    # Inicializador que transforma o diretório em um pacote Python legítimo
      │       ├── 📄 config.py      # Centralização de caminhos, parâmetros e variáveis globais
      │       ├── 📄 main.py        # Pipeline principal de processamento e treinamento
      │       └── 📄 predict_delivery.py # Script principal de inferência diária (ONNX)
      |       └── 📄 dashborad, indicators, models, risk, scoring, telegram_bot,...
      ├── 📄 historico_previsoes.csv # Base de dados histórica atualizada pelos bots das Actions
      ├── 📄 pyproject.toml         # Definição moderna do pacote, dependências e entrypoints CLI
      └── 📄 uv.lock                # Trava de versões para reprodutibilidade matemática via uv




## Instalação e Uso

O projeto é gerenciado de forma moderna utilizando o instalador e gerenciador de pacotes uv.
Se não possuir o uv, instale via shell:
   
      curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh

1. Preparar o Ambiente
Clone o repositório e sincronize o ambiente virtual determinístico instantaneamente:
   
         git clone [https://github.com/area-41/sugestock.git](https://github.com/area-41/sugestock.git)
         cd sugestock
         uv sync

3. Executar Localmente
O projeto está empacotado em modo editável. Você pode chamar o pipeline diretamente via uv run ou utilizar o entrypoint CLI registrado:

         # Executando a inferência diária diretamente através do pacote modular
         uv run python src/sugestock_modulo/predict_delivery.py
      
         # Ou executando o pipeline unificado de desenvolvimento via CLI registrada
         uv run executar-pipeline


# Análise

## 1. O Ganho Prático em Números (RAM, Espaço e Tempo)

Ao separar o processo de treino/conversão e consolidar a inferência com o ONNX Runtime, o consumo de recursos cai drasticamente.

| Métrica | Cenário Antigo (Apenas Keras/TF) | Cenário Novo (Otimizado com ONNX + uv) | Impacto Real |
| --- | --- | --- | --- |
| **Consumo de RAM** | ~1.5 GB a 2.5 GB (Crescia a cada loop devido a *memory leaks* de tensores) | **~350 MB a 500 MB** (Estabiliza após o carregamento da sessão leve) | **~75% de redução** na memória consumida durante o ciclo. |
| **Tamanho do Modelo** | ~4.5 MB por arquivo `.keras` | **~1.1 MB** por arquivo `.onnx` | **~4x menor**, reduzindo drasticamente o armazenamento na pasta `models/`. |
| **Tempo de Inferência** | ~50ms a 100ms por predição | **~2ms a 5ms** por predição | **Até 20x mais rápido** na etapa de gerar o preço de amanhã. |
| **Instalação do Ambiente** | ~3 a 5 minutos com `pip` tradicional | **< 15 segundos** usando o `uv` | Resolução e download de dependências quase instantâneos no Codespace. |


## 2. A Engenharia por Trás da Melhoria do ONNX

O grande segredo do ONNX no Sugestock é a **eliminação do overhead de grafos dinâmicos**.

* **Antes (Keras):** Toda vez que você chamava o `model.predict()`, o TensorFlow precisava alocar memória para gerenciar a sessão de tensores simbólicos do Keras, rastrear gradientes (mesmo em inferência) e interagir com o backend pesado do C++. No loop com 10 ações, esses tensores acumulavam na memória RAM (o bug do `keras_tensor`).
* **Depois (ONNX Runtime):** O `ort.InferenceSession` recebe um arquivo estático binário. Ele faz uma otimização chamada *Node Fusion* (fusão de nós), onde ele junta operações matemáticas sequenciais da LSTM em um único bloco compilado de C++. Ele não aloca lixo na RAM e executa a inferência de forma linear e isolada.

## 3. O Gerenciador `uv`

O **uv** entra como a espinha dorsal de infraestrutura do repositório, resolvendo gargalos críticos de ambiente e automação:

### Portabilidade e Reprodutibilidade Total

O `uv` utiliza o arquivo `pyproject.toml` (que descreve o projeto) e gera o `uv.lock`. Isso garante que, se rodar esse script em um Codespace, em uma máquina local ou em um servidor AWS, as versões do `tensorflow`, `tf2onnx` e `onnxruntime` serão **exatamente as mesmas**, eliminando o clássico *"na minha máquina funciona"*.

### Preparação para CI/CD e GitHub Actions

Ao rodar o Sugestock via GitHub Actions:

* Utilizando o `pip` tradicional para instalar o TensorFlow e outras dependências, o container do GitHub gastaria cerca de 3 a 4 minutos apenas baixando pacotes antes de iniciar o código.
* Com o `uv`, ele gerencia o cache de forma agressiva (`setup-uv`), execução via scripts CLI nativos (`uv run`) e faz instalações paralelas em Rust. O ambiente virtual é montado e atualizado em **segundos**, economizando minutos de execução a cada dia, **Pipelines Otimizados**.

### O MLOps
> [!IMPORTANT]
>
> Os modelos são gerados em formato `.onnx`, o script atual rodando apenas uma vez por semana para treinar e salvar os arquivos `.onnx`.
Nos outros dias da semana, um script secundário ultra-leve (sem sequer importar o TensorFlow, usando apenas `onnxruntime` e `yfinance`), consumindo menos RAM carrega os modelos salvos e envia os sinais para o Telegram em menos tempo!

---

### Sugestock V3

      sugestock/
      ├── config.yaml
      ├── main.py
      ├── requirements.txt
      ├── models/                  
      └── src/
            ├── sugestock.egg-info/
            └── sugestock_modulo/
                      ├── __init.py
                      ├── config.py
                      ├── dashboard.py
                      ├── indicators.py
                      ├── models.py
                      ├── risk.py
                      ├── scoring.py
                      ├── telegram_bot.py
                      └── utils.py


**Nota:** Ambiente gerenciado via UV e validado por pipeline de CI/CD.

---

### ⚠️ Disclaimer

> [!NOTE]
> **Este projeto tem fins estritamente educacionais e de auxílio analítico.** Investimentos em renda variável envolvem riscos significativos. As previsões geradas pelo SugeStock são baseadas em dados históricos e modelos matemáticos que não garantem retornos futuros. O sistema não deve ser utilizado como única fonte para tomada de decisão financeira.


---
**Desenvolvido por Victor Marques** - *Inteligência aplicada ao mercado de capitais.*
