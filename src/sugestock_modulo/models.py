import os
import shutil
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
import onnxruntime as ort
from sugestock_modulo.config import MODEL_DIR, WINDOW_SIZE, EPOCHS, BATCH_SIZE

FEATURES_LIST = ['Close', 'RSI', 'BB_Upper', 'BB_Lower']

def preparar_dados_lstm(data: pd.DataFrame):
    scaler = MinMaxScaler()
    scaled_data = scaler.fit_transform(data[FEATURES_LIST])
    X, y = [], []
    for i in range(WINDOW_SIZE, len(scaled_data)):
        X.append(scaled_data[i-WINDOW_SIZE:i])
        y.append(scaled_data[i, 0])
    return np.array(X).astype('float32'), np.array(y).astype('float32'), scaler

def treinar_e_exportar_onnx(ticker: str, X: np.ndarray, y: np.ndarray) -> str:
    model = Sequential([
        Input(shape=(X.shape[1], X.shape[2])),
        LSTM(100, return_sequences=True),
        Dropout(0.3),
        LSTM(100, return_sequences=False),
        Dropout(0.3),
        Dense(50, activation='relu'),
        Dense(1)
    ])
    model.compile(optimizer='adam', loss=tf.keras.losses.Huber(delta=1.0))
    model.fit(X, y, epochs=EPOCHS, batch_size=BATCH_SIZE, verbose=0)

    onnx_model_path = os.path.join(MODEL_DIR, f"{ticker}_lstm.onnx")
    temp_dir = os.path.join(MODEL_DIR, f"temp_{ticker}")
    model.export(temp_dir)
    
    os.system(f"python -m tf2onnx.convert --saved-model {temp_dir} --output {onnx_model_path} --opset 13")
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
        
    return onnx_model_path

def executar_inferencia_onnx(onnx_path: str, data: pd.DataFrame, scaler: MinMaxScaler) -> float:
    last_window_data = data[FEATURES_LIST].tail(WINDOW_SIZE)
    last_window_scaled = scaler.transform(last_window_data)
    last_window_final = np.expand_dims(last_window_scaled, axis=0).astype('float32')

    ort_session = ort.InferenceSession(onnx_path)
    input_name = ort_session.get_inputs()[0].name
    pred_scaled = ort_session.run(None, {input_name: last_window_final})[0]

    dummy = np.zeros((1, len(FEATURES_LIST)))
    dummy[0, 0] = pred_scaled[0, 0]
    return scaler.inverse_transform(dummy)[0, 0]