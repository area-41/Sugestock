import pandas as pd
import yfinance as yf
import os
import requests
from datetime import datetime, timedelta

# CONFIGURAÇÕES DO WHATSAPP (Substitua pelos seus dados)
# Dica: No GitHub, use Secrets para não expor seu telefone no código!
PHONE = os.getenv("WA_PHONE")
API_KEY = os.getenv("WA_API_KEY")

def enviar_whatsapp(mensagem):
    url = f"https://api.callmebot.com/whatsapp.php?phone={PHONE}&text={mensagem}&apikey={API_KEY}"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            print("Mensagem enviada com sucesso para o WhatsApp!")
        else:
            print(f"Erro ao enviar: {response.status_code}")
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

if __name__ == "__main__":
    gerar_relatorio()
