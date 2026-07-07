import pytz
import os
import pandas as pd
import yfinance as yf
from datetime import datetime

def eh_dia_util_b3():
    tz_sp = pytz.timezone('America/Sao_Paulo')
    agora = datetime.now(tz_sp)
    if agora.weekday() >= 5: return False
    feriados_fixos = ["01-01", "04-21", "05-01", "09-07", "10-12", "11-02", "11-15", "11-20", "12-25"]
    if agora.strftime('%m-%d') in feriados_fixos: return False
    return True

def calcular_performance_passada(ticker, data_log_path):
    if not os.path.exists(data_log_path): return None
    try:
        df_hist = pd.read_csv(data_log_path)
        filtro = df_hist[df_hist['ticker'] == ticker]
        if len(filtro) < 2: return None

        previsao_ontem = filtro.iloc[-2]['previsao_ia']
        preco_real_hoje = yf.Ticker(ticker).history(period="1d")['Close'].iloc[-1]

        erro = abs((previsao_ontem - preco_real_hoje) / preco_real_hoje) * 100
        return round(100 - erro, 2)
    except:
        return None