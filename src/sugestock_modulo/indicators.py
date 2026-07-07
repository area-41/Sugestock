import pandas as pd
import numpy as np

def calcular_indicadores(data):
    data = data.copy()
    delta = data['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    data['RSI'] = 100 - (100 / (1 + (gain / (loss + 1e-9))))
    
    # Médias Móveis Essenciais
    data['MM20'] = data['Close'].rolling(20).mean()
    data['MM50'] = data['Close'].rolling(50).mean()
    data['MM200'] = data['Close'].rolling(200).mean()
    
    # Bandas de Bollinger e Volatilidade
    data['STD20'] = data['Close'].rolling(20).std()
    data['BB_Upper'] = data['MM20'] + (data['STD20'] * 2)
    data['BB_Lower'] = data['MM20'] - (data['STD20'] * 2)
    
    # MACD Linear Clássico
    data['EMA12'] = data['Close'].ewm(span=12, adjust=False).mean()
    data['EMA26'] = data['Close'].ewm(span=26, adjust=False).mean()
    data['MACD'] = data['EMA12'] - data['EMA26']
    data['Signal_Line'] = data['MACD'].ewm(span=9, adjust=False).mean()
    
    # ATR (Average True Range)
    high_low = data['High'] - data['Low']
    high_close = np.abs(data['High'] - data['Close'].shift())
    low_close = np.abs(data['Low'] - data['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = ranges.max(axis=1)
    data['ATR'] = true_range.rolling(14).mean()
    
    return data.dropna()