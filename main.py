import matplotlib
matplotlib.use('Agg') # Evita erro de interface gráfica no Codespaces/Actions
import yfinance as yf
import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime
from sklearn.ensemble import RandomForestRegressor

# Tickers atualizados (removidos os que deram erro persistente ou ajustados)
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
    # Baixa os dados e remove colunas que falharam (dropna no eixo 1)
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

    # CORREÇÃO EOFError: Verifica se o arquivo existe E NÃO está vazio
    if os.path.exists(MODEL_FILE) and os.path.getsize(MODEL_FILE) > 0:
        try:
            model = joblib.load(MODEL_FILE)
        except EOFError:
            print("Modelo corrompido, criando um novo...")
            model = RandomForestRegressor(n_estimators=100)
    else:
        model = RandomForestRegressor(n_estimators=100)
    
    model.fit(X, y)
    joblib.dump(model, MODEL_FILE)

    prediction = model.predict(X.iloc[[-1]])[0]

    new_log = pd.DataFrame({
        'data': [datetime.now().strftime('%Y-%m-%d')],
        'ticker': [top_stock],
        'previsao': [round(prediction, 2)],
        'preco_atual': [round(stock_data['Close'].iloc[-1], 2)]
    })
    
    if not os.path.exists(DATA_LOG):
        new_log.to_csv(DATA_LOG, index=False)
    else:
        new_log.to_csv(DATA_LOG, mode='a', header=False, index=False)
    
    print(f"Sucesso! Previsão salva.")
    return raw_data, [top_stock]

def commit_changes():
    if os.getenv('GITHUB_ACTIONS') or os.path.exists('.git'):
        os.system('git config --global user.name "GitHub Action"')
        os.system('git config --global user.email "action@github.com"')
        os.system('git add modelo_acoes.pkl historico_previsoes.csv')
        os.system('git commit -m "Update: Previsão diária [skip ci]" || echo "Sem mudanças"')
        if os.getenv('GITHUB_ACTIONS'):
            os.system('git push')

if __name__ == "__main__":
    data, top_list = daily_cycle()
    commit_changes()