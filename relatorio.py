import pandas as pd
import yfinance as yf
import os
import requests
from datetime import datetime, timedelta

import urllib.parse

# CONFIGURAÇÕES DO WHATSAPP (Substitua pelos seus dados)
# Dica: No GitHub, use Secrets para não expor seu telefone no código!
PHONE = os.getenv("WA_PHONE")
API_KEY = os.getenv("WA_API_KEY")

def enviar_whatsapp(mensagem):
    # Codifica a mensagem para o formato de URL (resolve problemas de espaços e emojis)
    mensagem_codificada = urllib.parse.quote(mensagem)
    url = f"https://api.callmebot.com/whatsapp.php?phone={PHONE}&text={mensagem_codificada}&apikey={API_KEY}"
    
    try:
        response = requests.get(url)
        # O CallMeBot às vezes retorna 200, 201 ou até 202. 
        # Vamos considerar qualquer 2xx como sucesso no log, mas focar na correção da URL.
        if response.ok:
            print("Mensagem enviada com sucesso para o WhatsApp!")
        else:
            print(f"Erro ao enviar: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Falha na conexão: {e}")



def gerar_relatorio():
    arquivo_log = "historico_previsoes.csv"
    if not os.path.exists(arquivo_log): return

    df_historico = pd.read_csv(arquivo_log)
    df_historico['data'] = pd.to_datetime(df_historico['data'])
    ultima_data = df_historico['data'].max()
    df_hoje = df_historico[df_historico['data'] == ultima_data]

    # Construindo o corpo da mensagem
    msg_zap = f"*RESUMO QUANTECH - {ultima_data.strftime('%d/%m/%Y')}*%0A%0A"

    for _, linha in df_hoje.iterrows():
        ticker = linha['ticker']
        try:
            hist = yf.Ticker(ticker).history(period="1mo")
            preco_atual = hist['Close'].iloc[-1]
            
            # Cálculo rápido de Bollinger
            ma20 = hist['Close'].rolling(20).mean().iloc[-1]
            std20 = hist['Close'].rolling(20).std().iloc[-1]
            percent_b = ((preco_atual - (ma20 - 2*std20)) / (4*std20)) * 100

            # Formatação para URL (Trocar espaços por + ou %20)
            rec = "🟢COMPRA" if linha['recomendacao'] == "COMPRA" else "🔴VENDA" if linha['recomendacao'] == "VENDA" else "⚪MANTER"
            
            item = f"*{ticker}*: {rec}%0A"
            item += f"Preço: R$ {preco_atual:.2f}%0A"
            item += f"Alvo: R$ {linha['previsao_ia']:.2f}%0A"
            item += f"Bollinger: {percent_b:.1f}%25%0A%0A"
            msg_zap += item
        except: continue

    # Disparar
    enviar_whatsapp(msg_zap)


def gerar_analise_detalhada(arquivo_log="historico_previsoes.csv"):
    try:
        df = pd.read_csv(arquivo_log)
        df['data'] = pd.to_datetime(df['data'])
        hoje = df['data'].max()
        
        print(f"\n===== RELATÓRIO DE DESEMPENHO ({hoje.strftime('%d/%m/%Y')}) =====")
        
        tickers = df['ticker'].unique()
        
        for ticker in tickers:
            # Filtrar dados da ação específica
            dados_ticker = df[df['ticker'] == ticker].sort_values('data')
            if dados_ticker.empty: continue
            
            # 1. Variação Diária (Último fechamento vs Penúltimo)
            info_atual = yf.Ticker(ticker).history(period="2d")
            if len(info_atual) >= 2:
                var_diaria = ((info_atual['Close'].iloc[-1] / info_atual['Close'].iloc[-2]) - 1) * 100
            else:
                var_diaria = 0.0

            # 2. Desempenho Mensal (Aproximado últimos 30 dias)
            data_mes_passado = hoje - timedelta(days=30)
            df_mes = dados_ticker[dados_ticker['data'] >= data_mes_passado]
            
            if not df_mes.empty:
                preco_inicio = df_mes['preco_atual'].iloc[0]
                preco_fim = df_mes['preco_atual'].iloc[-1]
                perf_mensal = ((preco_fim / preco_inicio) - 1) * 100
            else:
                perf_mensal = 0.0

            # 3. Proximidade com Bollinger (Usando dados atuais do Yahoo Finance)
            # Precisamos recalcular os indicadores para o preço de agora
            hist = yf.Ticker(ticker).history(period="1mo")
            ma20 = hist['Close'].rolling(20).mean().iloc[-1]
            std20 = hist['Close'].rolling(20).std().iloc[-1]
            bb_upper = ma20 + (std20 * 2)
            bb_lower = ma20 - (std20 * 2)
            preco_atual = hist['Close'].iloc[-1]
            
            # Cálculo de proximidade (0% = Banda Inferior, 100% = Banda Superior)
            proximidade_bb = ((preco_atual - bb_lower) / (bb_upper - bb_lower)) * 100

            # Output formatado
            print(f"\nATIVO: {ticker}")
            print(f"  > Var. Diária: {var_diaria:>6.2f}%")
            print(f"  > Perf. Mensal: {perf_mensal:>5.2f}%")
            print(f"  > Posicionamento Bollinger: {proximidade_bb:.1f}%")
            
            if proximidade_bb > 90:
                print("    [!] Alerta: Sobrecomprado (Próximo à Banda Superior)")
            elif proximidade_bb < 10:
                print("    [!] Alerta: Sobrevendido (Próximo à Banda Inferior)")
            else:
                print("    [-] Tendência: Dentro da normalidade")

    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
    

if __name__ == "__main__":
    gerar_relatorio()
    gerar_analise_detalhada()
