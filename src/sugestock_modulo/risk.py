import os
import pandas as pd
import yfinance as yf
from sugestock_modulo.config import DATA_LOG

def calcular_performance_passada(ticker: str) -> float or None:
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

def calcular_gerenciamento_risco(preco_atual: float, atr_atual: float, multiplicador: float = 2.0):
    """
    Calcula o Stop Loss dinâmico usando o indicador ATR (Average True Range).
    """
    try:
        distancia_stop = atr_atual * multiplicador
        stop_loss = preco_atual - distancia_stop
        percentual_stop = (distancia_stop / preco_atual) * 100
        return round(stop_loss, 2), round(percentual_stop, 2)
    except:
        # Fallback padrão de 5% caso o ATR venha nulo ou inválido
        return round(preco_atual * 0.95, 2), 5.00