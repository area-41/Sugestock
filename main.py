import matplotlib
matplotlib.use('Agg') # Evita erro de interface gráfica no Codespaces/Actions
import yfinance as yf
import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime
from sklearn.ensemble import RandomForestRegressor

# Tickers atualizados
acoes_brasil = {
    "ITUB4.SA": "Itaú Unibanco",
    "PETR4.SA": "Petrobras",
    "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev",
    "BBDC4.SA": "Bradesco",
    "WEGE3.SA": "WEG",
    "BBAS3.SA": "Banco do Brasil",
    "ITSA4.SA": "Itaúsa",
    "B3SA3.SA": "B3",
    "GGBR4.SA": "Gerdau"
}

MODEL_FILE = "modelo_acoes.pkl"
DATA_LOG = "historico_previsoes.csv"
tickers = list(acoes_brasil.keys())

def daily_cycle():
    print(f"Coletando dados...")
    raw_data = yf.download(tickers, period="12mo")["Close"]
    raw_data = raw_data.dropna(axis=1, how='all') 
    
    returns = raw_data.pct_change()
    df_metrics = pd.DataFrame({
        "retorno_medio": returns.mean(),
        "volatilidade": returns.std(),
        "sharpe": returns.mean() / returns.std()
    }).dropna()

    def score_stock(row):
        score = 0
        if row["retorno_medio"] > 0: score += 1
        if row["sharpe"] > 0.5: score += 1
        if row["volatilidade"] < 0.03: score += 1
        return score

    df_metrics["score"] = df_metrics.apply(score_stock, axis=1)
    top_stock = df_metrics.sort_values("score", ascending=False).index[0]
    print(f"Top Stock: {top_stock}")

    stock_data = raw_data[[top_stock]].rename(columns={top_stock: 'Close'}).dropna()
    stock_data['Target'] = stock_data['Close'].shift(-1)
    stock_data['MA10'] = stock_data['Close'].rolling(10).mean()
    df_train = stock_data.dropna()

    X = df_train[['Close', 'MA10']]
    y = df_train['Target']

    # Gerenciar Modelo
    if os.path.exists(MODEL_FILE) and os.path.getsize(MODEL_FILE) > 0:
        try:
            model = joblib.load(MODEL_FILE)
        except:
            model = RandomForestRegressor(n_estimators=100)
    else:
        model = RandomForestRegressor(n_estimators=100)
    
    model.fit(X, y)
    joblib.dump(model, MODEL_FILE)

    prediction = model.predict(X.iloc[[-1]])[0]
    hoje_str = datetime.now().strftime('%Y-%m-%d')

    # --- LÓGICA DE SALVAMENTO SEM DUPLICATAS ---
    new_data = {
        'data': hoje_str,
        'ticker': top_stock,
        'previsao': round(prediction, 2),
        'preco_atual': round(stock_data['Close'].iloc[-1], 2)
    }

    if os.path.exists(DATA_LOG):
        df_log = pd.read_csv(DATA_LOG)
        # Remove a entrada do dia atual se ela já existir
        df_log = df_log[df_log['data'] != hoje_str]
        # Adiciona a nova versão
        df_log = pd.concat([df_log, pd.DataFrame([new_data])], ignore_index=True)
    else:
        df_log = pd.DataFrame([new_data])
    
    df_log.to_csv(DATA_LOG, index=False)
    # -------------------------------------------
    
    print(f"Sucesso! Previsão para {hoje_str} salva/atualizada.")
    return raw_data, [top_stock]

def commit_changes():
    if os.getenv('GITHUB_ACTIONS') or os.path.exists('.git'):
        os.system('git config --global user.name "GitHub Action"')
        os.system('git config --global user.email "action@github.com"')
        os.system('git add modelo_acoes.pkl historico_previsoes.csv')
        os.system('git commit -m "Update: Dados diários [skip ci]" || echo "Sem mudanças"')
        if os.getenv('GITHUB_ACTIONS'):
            os.system('git push')

if __name__ == "__main__":
    data, top_list = daily_cycle()
    commit_changes()
