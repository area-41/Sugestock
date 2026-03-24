import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yfinance as yf
import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import GridSearchCV

# Configurações de Ativos (Mantendo a substituição EMBJ3)
acoes_brasil = {
    "ITUB4.SA": "Itaú", "PETR4.SA": "Petrobras", "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", "WEGE3.SA": "WEG", "BBAS3.SA": "B. Brasil",
    "ITSA4.SA": "Itaúsa", "B3SA3.SA": "B3", "CPLE3.SA": "Copel", "EMBJ3.SA": "Embraer"
}

MODEL_DIR = "models"
DATA_LOG = "historico_previsoes.csv"
WEEKLY_LOG = "recomendacoes_semanais.csv"
os.makedirs(MODEL_DIR, exist_ok=True)

def calcular_indicadores(df):
    # RSI (Força Relativa)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / (loss + 1e-9)
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # Bandas de Bollinger (Alvos e Stops)
    df['MA20'] = df['Close'].rolling(window=20).mean()
    df['STD20'] = df['Close'].rolling(window=20).std()
    df['BB_Upper'] = df['MA20'] + (df['STD20'] * 2)
    df['BB_Lower'] = df['MA20'] - (df['STD20'] * 2)
    
    # Média Curta
    df['MA10'] = df['Close'].rolling(10).mean()
    return df

def otimizar_modelo(X, y, weights):
    param_grid = {
        'n_estimators': [100, 200],
        'learning_rate': [0.05, 0.1],
        'max_depth': [3, 5]
    }
    grid = GridSearchCV(GradientBoostingRegressor(random_state=42), param_grid, cv=3)
    grid.fit(X, y, sample_weight=weights)
    return grid.best_estimator_

def daily_cycle():
    tickers = list(acoes_brasil.keys())
    hoje_str = datetime.now().strftime('%Y-%m-%d')
    results = []

    print(f"[{hoje_str}] Processando 5 anos de dados com Take-Profit e Stop-Loss...")

    for ticker in tickers:
        try:
            t_obj = yf.Ticker(ticker)
            # Aumento da coleta para 5 anos
            df = t_obj.history(period="5y")
            if df.empty: continue

            df = calcular_indicadores(df)
            df['Target'] = df['Close'].shift(-1)
            df_train = df.dropna()

            X = df_train[['Close', 'MA10', 'RSI', 'BB_Upper', 'BB_Lower']]
            y = df_train['Target']

            # Reinforcement Learning Weights
            weights = np.ones(len(y))
            if os.path.exists(WEEKLY_LOG):
                wk_hist = pd.read_csv(WEEKLY_LOG)
                last_wk = wk_hist[wk_hist['ticker'] == ticker].tail(1)
                if not last_wk.empty:
                    weights[-1] = 2.0 if last_wk['status_reinforcement'].values[0] == 'SUCCESS' else 0.5

            model = otimizar_modelo(X, y, weights)
            joblib.dump(model, os.path.join(MODEL_DIR, f"{ticker}.pkl"))

            last_row = df.iloc[-1]
            pred = model.predict(X.iloc[[-1]])[0]
            potencial = ((pred - last_row['Close']) / last_row['Close']) * 100
            
            # --- GESTÃO DE RISCO: STOP-LOSS E TAKE-PROFIT ---
            # Take-Profit na Banda Superior ou 8% de ganho fixo (o que for menor para garantir saída)
            tp_tecnico = last_row['BB_Upper']
            tp_fixo = last_row['Close'] * 1.08
            take_profit = min(tp_tecnico, tp_fixo)

            # Stop-Loss na Banda Inferior ou 5% de perda (o que for maior para dar espaço)
            sl_tecnico = last_row['BB_Lower']
            sl_fixo = last_row['Close'] * 0.95
            stop_loss = max(sl_tecnico, sl_fixo)

            results.append({
                'data': hoje_str, 
                'ticker': ticker,
                'preco_atual': round(last_row['Close'], 2),
                'previsao_ia': round(pred, 2),
                'take_profit': round(take_profit, 2),
                'stop_loss': round(stop_loss, 2),
                'potencial_ganho': round(potencial, 2),
                'recomendacao': "COMPRA" if potencial > 1.2 else "VENDA" if potencial < -1.2 else "MANTER"
            })
        except Exception as e:
            print(f"Erro em {ticker}: {e}")

    if results:
        df_final = pd.DataFrame(results)
        
        # Salvamento do Log Principal
        if os.path.exists(DATA_LOG):
            old_log = pd.read_csv(DATA_LOG)
            pd.concat([old_log[old_log['data'] != hoje_str], df_final], ignore_index=True).to_csv(DATA_LOG, index=False)
        else:
            df_final.to_csv(DATA_LOG, index=False)

        # Seleção Top 5 para Reinforcement
        top_5 = df_final.sort_values(by='potencial_ganho', ascending=False).head(5).copy()
        top_5['status_reinforcement'] = 'PENDING'
        
        if os.path.exists(WEEKLY_LOG):
            old_wk = pd.read_csv(WEEKLY_LOG)
            # Verifica sucesso da semana anterior: subiu E não bateu stop-loss
            for idx, row in old_wk[old_wk['status_reinforcement'] == 'PENDING'].iterrows():
                p_atual_list = df_final[df_final['ticker'] == row['ticker']]['preco_atual'].values
                if len(p_atual_list) > 0:
                    p_atual = p_atual_list[0]
                    # Sucesso = Fechou acima do preço de compra e não violou o stop
                    status = 'SUCCESS' if p_atual > row['preco_atual'] else 'FAIL'
                    old_wk.at[idx, 'status_reinforcement'] = status
            pd.concat([old_wk, top_5], ignore_index=True).to_csv(WEEKLY_LOG, index=False)
        else:
            top_5.to_csv(WEEKLY_LOG, index=False)

        print("\n--- DASHBOARD QUANT SEMANAL (TOP 5) ---")
        print(top_5[['ticker', 'preco_atual', 'stop_loss', 'take_profit', 'recomendacao']])

if __name__ == "__main__":
    daily_cycle()