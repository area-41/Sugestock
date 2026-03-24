import matplotlib
matplotlib.use('Agg')
import yfinance as yf
import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime
from sklearn.ensemble import GradientBoostingRegressor

# Tickers atualizados incluindo Copel (CPLE6) e Embraer (EMBR3)
acoes_brasil = {
    "ITUB4.SA": "Itaú Unibanco", 
    "PETR4.SA": "Petrobras", 
    "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", 
    "WEGE3.SA": "WEG",
    "BBAS3.SA": "Banco do Brasil", 
    "ITSA4.SA": "Itaúsa", 
    "B3SA3.SA": "B3",
    "CPLE6.SA": "Copel", 
    "EMBR3.SA": "Embraer"
}

MODEL_DIR = "models"
DATA_LOG = "historico_previsoes.csv"
os.makedirs(MODEL_DIR, exist_ok=True)

def calcular_rsi(data, window=14):
    delta = data.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / (loss + 1e-9) # Evita divisão por zero
    return 100 - (100 / (1 + rs))

def get_recommendation(curr, pred):
    diff = (pred - curr) / curr
    if diff > 0.025: return "COMPRA FORTE"
    if diff > 0.008: return "COMPRA"
    if diff < -0.025: return "VENDA FORTE"
    if diff < -0.008: return "VENDA"
    return "MANTER"

def daily_cycle():
    tickers = list(acoes_brasil.keys())
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Iniciando análise de 10 ativos...")
    
    # Coleta de dados (2 anos para garantir estabilidade dos indicadores)
    raw_data = yf.download(tickers, period="2y", interval="1d")["Close"]
    hoje_str = datetime.now().strftime('%Y-%m-%d')
    results = []

    for ticker in tickers:
        if ticker not in raw_data or raw_data[ticker].isnull().all():
            continue

        df = raw_data[[ticker]].dropna().rename(columns={ticker: 'Close'})
        
        # Feature Engineering (Fundamentos Técnicos)
        df['MA10'] = df['Close'].rolling(window=10).mean()
        df['MA50'] = df['Close'].rolling(window=50).mean()
        df['RSI'] = calcular_rsi(df['Close'])
        df['Target'] = df['Close'].shift(-1)
        df_train = df.dropna()

        X = df_train[['Close', 'MA10', 'MA50', 'RSI']]
        y = df_train['Target']

        # --- LÓGICA DE REINFORCEMENT (AJUSTE DE PESOS) ---
        model_path = os.path.join(MODEL_DIR, f"{ticker}.pkl")
        weights = np.ones(len(y))
        
        if os.path.exists(DATA_LOG):
            log_antigo = pd.read_csv(DATA_LOG)
            last_entry = log_antigo[log_antigo['ticker'] == ticker].tail(1)
            
            if not last_entry.empty:
                erro_percentual = abs(last_entry['previsao'].values[0] - df['Close'].iloc[-1]) / df['Close'].iloc[-1]
                # Recompensa: Se o erro foi < 1%, dobra o peso da última experiência
                # Penalidade: Se errou muito, reduz a influência daquela amostra
                weights[-1] = 2.0 if erro_percentual < 0.01 else 0.5

        # Modelo Profissional (Gradient Boosting para capturar não-linearidades)
        model = GradientBoostingRegressor(n_estimators=150, learning_rate=0.05, max_depth=4)
        model.fit(X, y, sample_weight=weights)
        joblib.dump(model, model_path)

        # Previsão e Recomendação
        last_features = X.iloc[[-1]]
        prediction = model.predict(last_features)[0]
        preco_atual = df['Close'].iloc[-1]
        
        results.append({
            'data': hoje_str,
            'ticker': ticker,
            'empresa': acoes_brasil[ticker],
            'preco_atual': round(preco_atual, 2),
            'previsao': round(prediction, 2),
            'recomendacao': get_recommendation(preco_atual, prediction)
        })

    # Persistência dos Dados
    new_df = pd.DataFrame(results)
    if os.path.exists(DATA_LOG):
        old_log = pd.read_csv(DATA_LOG)
        # Mantém histórico, mas sobrescreve se rodar duas vezes no mesmo dia
        combined = pd.concat([old_log[old_log['data'] != hoje_str], new_df], ignore_index=True)
        combined.to_csv(DATA_LOG, index=False)
    else:
        new_df.to_csv(DATA_LOG, index=False)

    print("\n--- RELATÓRIO DE INVESTIMENTO ---")
    print(new_df[['ticker', 'preco_atual', 'previsao', 'recomendacao']])
    return new_df

if __name__ == "__main__":
    daily_cycle()
    # Para automação em GitHub Actions, o commit_changes() pode ser mantido aqui.
