import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yfinance as yf
import pandas as pd
import numpy as np
import os
import joblib
from datetime import datetime
from sklearn.preprocessing import MinMaxScaler
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
import pytz
import requests

# Silenciar logs desnecessários
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

# Configurações
acoes_brasil = {
    "ITUB4.SA": "Itaú", "PETR4.SA": "Petrobras", "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", "WEGE3.SA": "WEG", "BBAS3.SA": "B. Brasil",
    "ITSA4.SA": "Itaúsa", "B3SA3.SA": "B3", "CPLE3.SA": "Copel", "EMBJ3.SA": "Embraer"
}

MODEL_DIR = "models"
DATA_LOG = "historico_previsoes.csv"
DASH_IMG = "dashboard_investimento.png"
os.makedirs(MODEL_DIR, exist_ok=True)

def eh_dia_util_b3():
    """Valida se o mercado está aberto hoje."""
    tz_sp = pytz.timezone('America/Sao_Paulo')
    agora = datetime.now(tz_sp)
    
    if agora.weekday() >= 5:
        return False
    
    feriados_fixos = ["01-01", "04-21", "05-01", "09-07", "10-12", "11-02", "11-15", "11-20", "12-25"]
    if agora.strftime('%m-%d') in feriados_fixos:
        return False

    try:
        ibov = yf.Ticker("^BVSP")
        check_data = ibov.history(period="3d")
        if check_data.empty:
            return False
        
        ultima_negociacao = check_data.index[-1].to_pydatetime().replace(tzinfo=None)
        hoje_sem_tz = agora.replace(tzinfo=None)
        if (hoje_sem_tz - ultima_negociacao).days > 4:
            return False
            
    except Exception as e:
        print(f"Erro ao validar pregão: {e}")
        return True 
        
    return True

def calcular_indicadores(data):
    """Calcula RSI e Bandas de Bollinger."""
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

def preparar_dados_lstm(data, window=10):
    """Normaliza e estrutura dados para LSTM."""
    features = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']
    scaler = MinMaxScaler()
    scaled_data = scaler.fit_transform(data[features])
    X, y = [], []
    for i in range(window, len(scaled_data)):
        X.append(scaled_data[i-window:i])
        y.append(scaled_data[i, 0])
    return np.array(X).astype('float32'), np.array(y).astype('float32'), scaler

def criar_modelo_lstm(input_shape):
    model = Sequential([
        Input(shape=input_shape),
        LSTM(50, return_sequences=True),
        Dropout(0.2),
        LSTM(50, return_sequences=False),
        Dropout(0.2),
        Dense(25),
        Dense(1)
    ])
    model.compile(optimizer='adam', loss='mean_squared_error')
    return model

def enviar_relatorio_telegram(data, caminho_dashboard=None):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not token or not chat_id:
        print("Erro: Credenciais do Telegram não encontradas.")
        return

    resumo = "📋 *RESUMO DO DIA B3*\n\n"
    for _, row in data.iterrows():
        status = str(row['recomendacao']).upper()
        emoji = "🟢" if "COMPRA" in status else "🔴" if "VENDA" in status else "🟡"
        resumo += f"{emoji} *{row['ticker']}*: {status} (R$ {row['preco_atual']:.2f})\n"

    resumo += "\n_Análise gerada automaticamente pelo SugeStock._"
    
    url_texto = f"https://api.telegram.org/bot{token}/sendMessage"
    requests.post(url_texto, data={"chat_id": chat_id, "text": resumo, "parse_mode": "Markdown"})
    
    if caminho_dashboard and os.path.exists(caminho_dashboard):
        url_foto = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(caminho_dashboard, 'rb') as photo:
            requests.post(url_foto, data={'chat_id': chat_id}, files={'photo': photo})

def daily_cycle():
    if not eh_dia_util_b3():
        print("Hoje não há pregão na B3.")
        return

    hoje_str = datetime.now().strftime('%d/%m/%Y')
    results = []
    FEATURES_LIST = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']

    for ticker in acoes_brasil.keys():
        try:
            print(f"Processando {ticker}...")
            df_raw = yf.Ticker(ticker).history(period="5y")
            data = calcular_indicadores(df_raw)
            if len(data) < 50: continue

            X, y, scaler = preparar_dados_lstm(data)
            model = criar_modelo_lstm((X.shape[1], X.shape[2]))
            model.fit(X, y, epochs=5, batch_size=32, verbose=0)

            # Persistência do modelo e scaler
            model.save(os.path.join(MODEL_DIR, f"{ticker}_lstm.keras"))
            joblib.dump(scaler, os.path.join(MODEL_DIR, f"{ticker}_scaler.pkl"))

            last_window_data = data[FEATURES_LIST].tail(10)
            last_window_scaled = scaler.transform(last_window_data)
            last_window_final = np.expand_dims(last_window_scaled, axis=0).astype('float32')

            pred_scaled = model(last_window_final, training=False)
            dummy = np.zeros((1, len(FEATURES_LIST)))
            dummy[0, 0] = pred_scaled.numpy()[0, 0]
            pred_real = scaler.inverse_transform(dummy)[0, 0]

            last_close = data['Close'].iloc[-1]
            potencial = ((pred_real - last_close) / last_close) * 100

            results.append({
                'data': datetime.now().strftime('%Y-%m-%d'), 
                'ticker': ticker, 
                'preco_atual': round(last_close, 2),
                'previsao_ia': round(pred_real, 2), 
                'potencial_ganho': round(potencial, 2),
                'recomendacao': "COMPRA" if potencial > 1.2 else "VENDA" if potencial < -1.2 else "MANTER"
            })
            tf.keras.backend.clear_session()
        except Exception as e:
            print(f"Erro em {ticker}: {e}")

    if results:
        df_res = pd.DataFrame(results)
        
        # Salvar histórico CSV
        if os.path.exists(DATA_LOG):
            df_res.to_csv(DATA_LOG, mode='a', header=False, index=False)
        else:
            df_res.to_csv(DATA_LOG, index=False)

        # Gráfico de Dashboard
        df_res = df_res.sort_values(by='potencial_ganho', ascending=False)
        cores = ['#2ecc71' if x > 0 else '#e74c3c' for x in df_res['potencial_ganho']]

        plt.figure(figsize=(12, 6))
        bars = plt.bar(df_res['ticker'], df_res['potencial_ganho'], color=cores, edgecolor='black', alpha=0.8)
        plt.axhline(0, color='black', linewidth=1.2)
        plt.grid(axis='y', linestyle='--', alpha=0.6)

        for bar in bars:
            yval = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2, yval + (0.2 if yval > 0 else -0.8), 
                     f'{yval:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')

        plt.title(f"Previsão de Potencial de Valorização - {hoje_str}", fontsize=14, pad=35)
        plt.ylabel("Potencial Esperado (%)", fontsize=12)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(DASH_IMG, dpi=150)
        plt.close()

        enviar_relatorio_telegram(df_res, DASH_IMG)

if __name__ == "__main__":
    daily_cycle()