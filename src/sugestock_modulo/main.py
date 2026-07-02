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

# --- NOVOS IMPORTS PARA ONNX ---
import tf2onnx
import onnxruntime as ort

# Silenciar logs desnecessários
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
tf.get_logger().setLevel('ERROR')

# src/sugestock_modulo/main.py

# --- CONFIGURAÇÕES ---
acoes_brasil = {
    "ITUB4.SA": "Itaú", "PETR4.SA": "Petrobras", "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", "WEGE3.SA": "WEG", "BBAS3.SA": "B. Brasil",
    "ITSA4.SA": "Itaúsa", "B3SA3.SA": "B3", "CPLE3.SA": "Copel", "EMBJ3.SA": "Embraer"
}

MODEL_DIR = "models"
DATA_LOG = "historico_previsoes.csv"
DASH_IMG = "dashboard_investimento.png"
os.makedirs(MODEL_DIR, exist_ok=True)

# --- FUNÇÕES DE APOIO ---

def eh_dia_util_b3():
    tz_sp = pytz.timezone('America/Sao_Paulo')
    agora = datetime.now(tz_sp)
    if agora.weekday() >= 5: return False
    feriados_fixos = ["01-01", "04-21", "05-01", "09-07", "10-12", "11-02", "11-15", "11-20", "12-25"]
    if agora.strftime('%m-%d') in feriados_fixos: return False
    return True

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

def preparar_dados_lstm(data, window=10):
    features = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']
    scaler = MinMaxScaler()
    scaled_data = scaler.fit_transform(data[features])
    X, y = [], []
    for i in range(window, len(scaled_data)):
        X.append(scaled_data[i-window:i])
        y.append(scaled_data[i, 0])
    return np.array(X).astype('float32'), np.array(y).astype('float32'), scaler

def criar_modelo_lstm_refinado(input_shape):
    model = Sequential([
        Input(shape=input_shape),
        LSTM(100, return_sequences=True),
        Dropout(0.3),
        LSTM(100, return_sequences=False),
        Dropout(0.3),
        Dense(50, activation='relu'),
        Dense(1)
    ])
    huber = tf.keras.losses.Huber(delta=1.0)
    model.compile(optimizer='adam', loss=huber)
    return model

def calcular_performance_passada(ticker):
    if not os.path.exists(DATA_LOG): return None
    try:
        df_hist = pd.read_csv(DATA_LOG)
        filtro = df_hist[df_hist['ticker'] == ticker]
        if len(filtro) < 2: return None

        previsao_ontem = filtro.iloc[-2]['previsao_ia']
        preco_real_hoje = yf.Ticker(ticker).history(period="1d")['Close'].iloc[-1]

        erro = abs((previsao_ontem - preco_real_hoje) / preco_real_hoje) * 100
        return round(100 - erro, 2)
    except:
        return None

def enviar_relatorio_telegram(df_results, caminho_dashboard=None):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id: return

    resumo = "📋 *SUGESTOCK: RELATÓRIO DE PREVISÕES ONNX*\n\n"
    for _, row in df_results.iterrows():
        acerto = calcular_performance_passada(row['ticker'])
        txt_acerto = f"🎯 Precisão: {acerto}%" if acerto else "🆕 Estreia"

        status = str(row['recomendacao']).upper()
        emoji = "🟢" if "COMPRA" in status else "🔴" if "VENDA" in status else "🟡"

        resumo += f"{emoji} *{row['ticker']}*: {status}\n"
        resumo += f"   💰 Preço: R$ {row['preco_atual']:.2f}\n"
        resumo += f"   📊 {txt_acerto}\n\n"

    resumo += "_IA Refinada (LSTM + Huber Loss + ONNX Runtime)_"

    requests.post(f"https://api.telegram.org/bot{token}/sendMessage", 
                  data={"chat_id": chat_id, "text": resumo, "parse_mode": "Markdown"})

    if caminho_dashboard and os.path.exists(caminho_dashboard):
        with open(caminho_dashboard, 'rb') as photo:
            requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", 
                          data={'chat_id': chat_id}, files={'photo': photo})

# --- CICLO PRINCIPAL ---

def daily_cycle():
    hoje_str = datetime.now().strftime('%d/%m/%Y')
    results = []
    FEATURES_LIST = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']

    for ticker in acoes_brasil.keys():
        try:
            print(f"Treinando e convertendo {ticker}...")
            df_raw = yf.Ticker(ticker).history(period="2y")
            data = calcular_indicadores(df_raw)
            if len(data) < 50: continue

            X, y, scaler = preparar_dados_lstm(data)
            
            # 1. Treinamento Keras
            model = criar_modelo_lstm_refinado((X.shape[1], X.shape[2]))
            model.fit(X, y, epochs=15, batch_size=32, verbose=0)

            # ================= CORREÇÃO EXPORT KERAS 3 =================
            onnx_model_path = os.path.join(MODEL_DIR, f"{ticker}_lstm.onnx")
            temp_saved_model_dir = os.path.join(MODEL_DIR, f"temp_saved_model_{ticker}")
            
            # Keras 3 usa model.export() para gerar a pasta SavedModel do TensorFlow
            model.export(temp_saved_model_dir)
            
            # Converte via CLI de forma isolada usando a pasta exportada
            os.system(f"python -m tf2onnx.convert --saved-model {temp_saved_model_dir} --output {onnx_model_path} --opset 13")
            
            # Limpa o diretório temporário
            if os.path.exists(temp_saved_model_dir):
                import shutil
                shutil.rmtree(temp_saved_model_dir)
            # ===========================================================

            # 3. Preparação dos dados para a Inferência
            last_window_data = data[FEATURES_LIST].tail(10)
            last_window_scaled = scaler.transform(last_window_data)
            last_window_final = np.expand_dims(last_window_scaled, axis=0).astype('float32')

            # 4. Inferência usando o ONNX Runtime
            ort_session = ort.InferenceSession(onnx_model_path)
            input_name = ort_session.get_inputs()[0].name
            
            # Garanta que os dados estejam exatamente no formato float32 esperado pelo ONNX
            input_data = np.array(last_window_final, dtype=np.float32)
            
            # Executa a inferência mapeando o nome correto obtido do modelo
            pred_scaled = ort_session.run(None, {input_name: input_data})[0]

            # 5. Pós-processamento do resultado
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

            # Salvar scaler e limpar sessão do TF para liberar RAM
            joblib.dump(scaler, os.path.join(MODEL_DIR, f"{ticker}_scaler.pkl"))
            tf.keras.backend.clear_session()

        except Exception as e:
            print(f"Erro em {ticker}: {e}")

    if results:
        df_res = pd.DataFrame(results)
        header = not os.path.exists(DATA_LOG)
        df_res.to_csv(DATA_LOG, mode='a', header=header, index=False)

        # Dashboard Visual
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

        enviar_relatorio_telegram(df_res, DASH_IMG)

if __name__ == "__main__":
    daily_cycle()