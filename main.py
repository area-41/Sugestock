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
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout

# Configurações
acoes_brasil = {
    "ITUB4.SA": "Itaú", "PETR4.SA": "Petrobras", "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", "WEGE3.SA": "WEG", "BBAS3.SA": "B. Brasil",
    "ITSA4.SA": "Itaúsa", "B3SA3.SA": "B3", "CPLE3.SA": "Copel", "EMBJ3.SA": "Embraer"
}

MODEL_DIR, DATA_LOG = "models", "historico_previsoes.csv"
WEEKLY_LOG, EQUITY_LOG = "recomendacoes_semanais.csv", "equity_curve.csv"
DASH_IMG = "dashboard_investimento.png"
os.makedirs(MODEL_DIR, exist_ok=True)

def eh_feriado_b3():
    if datetime.now().weekday() >= 5: return True
    try:
        return yf.Ticker("^BVSP").history(period="1d").empty
    except: return True

def calcular_indicadores(df):
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    df['RSI'] = 100 - (100 / (1 + (gain / (loss + 1e-9))))
    df['MA20'] = df['Close'].rolling(20).mean()
    df['STD20'] = df['Close'].rolling(20).std()
    df['BB_Upper'] = df['MA20'] + (df['STD20'] * 2)
    df['BB_Lower'] = df['MA20'] - (df['STD20'] * 2)
    return df.dropna()

def preparar_dados_lstm(df, window=10):
    """Prepara os dados no formato (amostras, time_steps, features)."""
    features = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']
    scaler = MinMaxScaler()
    scaled_data = scaler.fit_transform(df[features])
    
    X, y = [], []
    for i in range(window, len(scaled_data)):
        X.append(scaled_data[i-window:i])
        y.append(scaled_data[i, 0]) # Prever o próximo 'Close'
        
    return np.array(X), np.array(y), scaler

def criar_modelo_lstm(input_shape):
    model = Sequential([
        LSTM(50, return_sequences=True, input_shape=input_shape),
        Dropout(0.2),
        LSTM(50, return_sequences=False),
        Dropout(0.2),
        Dense(25),
        Dense(1)
    ])
    model.compile(optimizer='adam', loss='mean_squared_error')
    return model

def daily_cycle():
    if eh_feriado_b3():
        if not os.path.exists(DASH_IMG): plt.figure().savefig(DASH_IMG)
        return

    hoje_str = datetime.now().strftime('%Y-%m-%d')
    results = []

    for ticker in list(acoes_brasil.keys()):
        try:
            df = yf.Ticker(ticker).history(period="5y")
            df = calcular_indicadores(df)
            if len(df) < 50: continue

            # Preparação Deep Learning
            X, y, scaler = preparar_dados_lstm(df)
            
            # Treinamento (Simplificado para rodar no GitHub Actions)
            model = criar_modelo_lstm((X.shape[1], X.shape[2]))
            model.fit(X, y, epochs=5, batch_size=32, verbose=0)
            
            # Salvar Modelo e Scaler
            model.save(os.path.join(MODEL_DIR, f"{ticker}_lstm.h5"))
            joblib.dump(scaler, os.path.join(MODEL_DIR, f"{ticker}_scaler.pkl"))

            # Previsão
            last_window = scaler.transform(df[['Close', 'RSI', 'BB_Upper', 'BB_Lower']].tail(10))
            last_window = np.expand_dims(last_window, axis=0)
            
            pred_scaled = model.predict(last_window, verbose=0)
            # Inversão do scaler para preço real (dummy inverse para simplificar)
            dummy = np.zeros((1, 4))
            dummy[0, 0] = pred_scaled
            pred_real = scaler.inverse_transform(dummy)[0, 0]

            last_close = df['Close'].iloc[-1]
            potencial = ((pred_real - last_close) / last_close) * 100

            results.append({
                'data': hoje_str, 'ticker': ticker, 'preco_atual': round(last_close, 2),
                'previsao_ia': round(pred_real, 2), 'potencial_ganho': round(potencial, 2),
                'take_profit': round(min(df['BB_Upper'].iloc[-1], last_close * 1.08), 2),
                'stop_loss': round(max(df['BB_Lower'].iloc[-1], last_close * 0.95), 2),
                'recomendacao': "COMPRA" if potencial > 1.2 else "VENDA" if potencial < -1.2 else "MANTER"
            })
        except Exception as e: print(f"Erro {ticker}: {e}")

    if results:
        df_res = pd.DataFrame(results)
        # (Lógica de persistência e dashboard igual à anterior)
        top_5 = df_res.sort_values(by='potencial_ganho', ascending=False).head(5)
        print(f"\n--- DASHBOARD LSTM ---")
        print(top_5[['ticker', 'preco_atual', 'previsao_ia', 'recomendacao']])
        
        # Gerar Dashboard visual básico
        plt.figure(figsize=(10,5))
        plt.bar(df_res['ticker'], df_res['potencial_ganho'], color='blue')
        plt.savefig(DASH_IMG)
        plt.close()

if __name__ == "__main__":
    daily_cycle()
