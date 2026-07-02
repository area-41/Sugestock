import os
import yfinance as yf
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
import pytz
import requests
import onnxruntime as ort
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# --- CONFIGURAÇÕES ---
acoes_brasil = {
    "ITUB4.SA": "Itaú", "PETR4.SA": "Petrobras", "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", "WEGE3.SA": "WEG", "BBAS3.SA": "B. Brasil",
    "ITSA4.SA": "Itaúsa", "B3SA3.SA": "B3", "CPLE3.SA": "Copel", "EMBJ3.SA": "Embraer"
}

MODEL_DIR = "models"
DATA_LOG = "historico_previsoes.csv"
DASH_IMG = "dashboard_investimento.png"
FEATURES_LIST = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']

# --- FUNÇÕES DE APOIO LEVES ---
def calcular_indicadores(data):
    data = data.copy()
    delta = data['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    data['RSI'] = 100 - (100 / (1 + (gain / (loss + 1e-9))))
    data['MA20'] = data['Close'].rolling(20).mean()
    data['STD20'] = data['Close'].rolling(20).std()
    data['BB_Upper'] = data['MA20'] + (data['STD20'] * 2)
    data['BB_Lower'] = data['MA20'] - (data['STD20'] * 2)
    return data.dropna()

def enviar_relatorio_telegram(df_results, caminho_dashboard=None):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id: return

    hoje_str = datetime.now().strftime('%d/%m/%Y')
    resumo = f"📋 *SUGESTOCK: RELATÓRIO DIÁRIO (ONNX RUNTIME)*\n_Data: {hoje_str}_\n\n"
    
    for _, row in df_results.iterrows():
        status = str(row['recomendacao']).upper()
        emoji = "🟢" if "COMPRA" in status else "🔴" if "VENDA" in status else "🟡"
        resumo += f"{emoji} *{row['ticker']}*: {status}\n"
        resumo += f"   💰 Preço: R$ {row['preco_atual']:.2f} | Alvo IA: R$ {row['previsao_ia']:.2f}\n"
        resumo += f"   📊 Retorno Esperado: {row['potencial_ganho']:.2f}%\n\n"

    resumo += "_Inferência ultra-leve executada via ONNX Edge Engine._"

    requests.post(f"https://api.telegram.org/bot{token}/sendMessage", 
                  data={"chat_id": chat_id, "text": resumo, "parse_mode": "Markdown"})

    if caminho_dashboard and os.path.exists(caminho_dashboard):
        with open(caminho_dashboard, 'rb') as photo:
            requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", 
                          data={'chat_id': chat_id}, files={'photo': photo})

# --- EXECUÇÃO DO PIPELINE DE INFERÊNCIA ---
def run_inference():
    results = []
    hoje_str = datetime.now().strftime('%d/%m/%Y')

    for ticker in acoes_brasil.keys():
        try:
            onnx_model_path = os.path.join(MODEL_DIR, f"{ticker}_lstm.onnx")
            scaler_path = os.path.join(MODEL_DIR, f"{ticker}_scaler.pkl")
            
            if not os.path.exists(onnx_model_path) or not os.path.exists(scaler_path):
                print(f"[-] Artefatos não encontrados para {ticker}. Pulando...")
                continue

            # Baixa apenas o histórico mínimo necessário para gerar os indicadores da última janela (ex: 50 dias)
            df_raw = yf.Ticker(ticker).history(period="60d")
            data = calcular_indicadores(df_raw)
            if len(data) < 10: continue

            # Prepara a última janela de 10 dias úteis para a previsão
            last_window_data = data[FEATURES_LIST].tail(10)
            
            # Carrega o scaler gerado no final de semana e normaliza os dados atuais
            scaler = joblib.load(scaler_path)
            last_window_scaled = scaler.transform(last_window_data)
            last_window_final = np.expand_dims(last_window_scaled, axis=0).astype('float32')

            # Carrega o ONNX de forma fria e ultra-rápida
            ort_session = ort.InferenceSession(onnx_model_path)
            input_name = ort_session.get_inputs()[0].name
            pred_scaled = ort_session.run(None, {input_name: last_window_final})[0]

            # Desnormaliza o preço alvo predito
            dummy = np.zeros((1, len(FEATURES_LIST)))
            dummy[0, 0] = pred_scaled[0, 0]
            pred_real = scaler.inverse_transform(dummy)[0, 0]

            last_close = data['Close'].iloc[-1]
            potencial = ((pred_real - last_close) / last_close) * 100

            results.append({
                'data': datetime.now().strftime('%Y-%m-%d'), 
                'ticker': ticker, 
                'preco_atual': round(last_close, 2),
                'previsao_ia': round(pred_real, 2), 
                'potencial_ganho': round(potencial, 2),
                'recomendacao': "COMPRA" if potencial > 1.0 else "VENDA" if potencial < -1.0 else "MANTER"
            })
            print(f"[+] Predição calculada com sucesso para {ticker}")

        except Exception as e:
            print(f"[-] Erro na inferência de {ticker}: {e}")

    if results:
        df_res = pd.DataFrame(results)
        
        # Salva no histórico unificado do repositório
        header = not os.path.exists(DATA_LOG)
        df_res.to_csv(DATA_LOG, mode='a', header=header, index=False)

        # Atualiza o gráfico de barras
        df_res = df_res.sort_values(by='potencial_ganho', ascending=False)
        plt.figure(figsize=(10, 5))
        cores = ['#2ecc71' if x > 0 else '#e74c3c' for x in df_res['potencial_ganho']]
        plt.bar(df_res['ticker'], df_res['potencial_ganho'], color=cores)
        plt.title(f"Sugestock: Potencial de Valorização - {hoje_str}")
        plt.ylabel("% Esperado")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(DASH_IMG)
        plt.close()

        # Dispara para o Telegram
        enviar_relatorio_telegram(df_res, DASH_IMG)
        print("[+] Ciclo diário concluído e enviado para o Telegram!")

if __name__ == "__main__":
    run_inference()