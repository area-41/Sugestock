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
from sklearn.metrics import mean_absolute_error, mean_squared_error

# 1. CONFIGURAÇÕES TÉCNICAS
acoes_brasil = {
    "ITUB4.SA": "Itaú", "PETR4.SA": "Petrobras", "VALE3.SA": "Vale",
    "ABEV3.SA": "Ambev", "WEGE3.SA": "WEG", "BBAS3.SA": "B. Brasil",
    "ITSA4.SA": "Itaúsa", "B3SA3.SA": "B3", "CPLE3.SA": "Copel", "EMBJ3.SA": "Embraer"
}

MODEL_DIR, DATA_LOG = "models", "historico_previsoes.csv"
WEEKLY_LOG, METRICS_LOG = "recomendacoes_semanais.csv", "performance_modelos.csv"
EQUITY_LOG, DASH_IMG = "equity_curve.csv", "dashboard_investimento.png"
os.makedirs(MODEL_DIR, exist_ok=True)

# 2. FUNÇÕES DE SUPORTE
def eh_feriado_b3():
    hoje = datetime.now()
    if hoje.weekday() >= 5: return True
    try:
        teste_ibov = yf.Ticker("^BVSP").history(period="1d")
        return teste_ibov.empty
    except: return True

def calcular_indicadores(df):
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    df['RSI'] = 100 - (100 / (1 + (gain / (loss + 1e-9))))
    df['MA20'], df['STD20'] = df['Close'].rolling(20).mean(), df['Close'].rolling(20).std()
    df['BB_Upper'], df['BB_Lower'] = df['MA20'] + (df['STD20'] * 2), df['MA20'] - (df['STD20'] * 2)
    df['MA10'] = df['Close'].rolling(10).mean()
    return df

def gerar_dashboard(df_res):
    """Cria a visualização das previsões do dia."""
    plt.figure(figsize=(12, 6))
    df_plot = df_res.sort_values('potencial_ganho', ascending=True)
    colors = ['red' if x < 0 else 'green' for x in df_plot['potencial_ganho']]
    
    plt.barh(df_plot['ticker'], df_plot['potencial_ganho'], color=colors)
    plt.title(f"Sugestock IA: Potencial de Ganho ({datetime.now().strftime('%d/%m/%Y')})")
    plt.axvline(0, color='black', lw=0.8)
    plt.grid(axis='x', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(DASH_IMG)
    plt.close()

def persistir_csv(df_novo, arquivo):
    if os.path.exists(arquivo):
        df_antigo = pd.read_csv(arquivo)
        pd.concat([df_antigo, df_novo], ignore_index=True).to_csv(arquivo, index=False)
    else:
        df_novo.to_csv(arquivo, index=False)

# 3. CICLO PRINCIPAL
def daily_cycle():
    if eh_feriado_b3():
        print("Mercado B3 fechado. Criando arquivo vazio para evitar erro no Git.")
        if not os.path.exists(DASH_IMG):
            plt.figure().savefig(DASH_IMG)
        return

    tickers = list(acoes_brasil.keys())
    hoje_str = datetime.now().strftime('%Y-%m-%d')
    results, metrics_list = [], []

    print(f"[{hoje_str}] Iniciando processamento quantitativo...")

    for ticker in tickers:
        try:
            t_obj = yf.Ticker(ticker)
            df = calcular_indicadores(t_obj.history(period="5y"))
            if len(df) < 60: continue

            df['Target'] = df['Close'].shift(-1)
            df_train = df.dropna()
            X, y = df_train[['Close', 'MA10', 'RSI', 'BB_Upper', 'BB_Lower']], df_train['Target']

            # Reinforcement Weighting
            weights = np.ones(len(y))
            if os.path.exists(WEEKLY_LOG):
                hist = pd.read_csv(WEEKLY_LOG)
                last = hist[hist['ticker'] == ticker].tail(1)
                if not last.empty:
                    weights[-1] = 2.5 if last['status_reinforcement'].values[0] == 'SUCCESS' else 0.5

            # Otimização via GridSearchCV
            model = GridSearchCV(
                GradientBoostingRegressor(random_state=42),
                {'n_estimators': [100], 'max_depth': [3, 5]}, cv=3
            ).fit(X, y, sample_weight=weights).best_estimator_
            
            joblib.dump(model, os.path.join(MODEL_DIR, f"{ticker}.pkl"))

            # Métricas
            y_pred = model.predict(X)
            metrics_list.append({'data': hoje_str, 'ticker': ticker, 'mae': round(mean_absolute_error(y, y_pred), 4)})

            # Previsão Final
            last_row = df.iloc[-1]
            pred = model.predict(X.iloc[[-1]])[0]
            potencial = ((pred - last_row['Close']) / last_row['Close']) * 100

            results.append({
                'data': hoje_str, 'ticker': ticker, 'preco_atual': round(last_row['Close'], 2),
                'previsao_ia': round(pred, 2), 'potencial_ganho': round(potencial, 2),
                'take_profit': round(min(last_row['BB_Upper'], last_row['Close'] * 1.08), 2),
                'stop_loss': round(max(last_row['BB_Lower'], last_row['Close'] * 0.95), 2),
                'recomendacao': "COMPRA" if potencial > 1.2 else "VENDA" if potencial < -1.2 else "MANTER"
            })
        except Exception as e:
            print(f"Erro em {ticker}: {e}")

    # PERSISTÊNCIA E DASHBOARD
    if results:
        df_res = pd.DataFrame(results)
        persistir_csv(df_res, DATA_LOG)
        persistir_csv(pd.DataFrame(metrics_list), METRICS_LOG)

        top_5 = df_res.sort_values(by='potencial_ganho', ascending=False).head(5).copy()
        top_5['status_reinforcement'] = 'PENDING'

        if os.path.exists(WEEKLY_LOG):
            old_wk = pd.read_csv(WEEKLY_LOG)
            lucro_atual = 0
            for idx, row in old_wk[old_wk['status_reinforcement'] == 'PENDING'].iterrows():
                p_atual = df_res[df_res['ticker'] == row['ticker']]['preco_atual'].values
                if len(p_atual) > 0:
                    sucesso = p_atual[0] > row['preco_atual']
                    old_wk.at[idx, 'status_reinforcement'] = 'SUCCESS' if sucesso else 'FAIL'
                    lucro_atual += 2.0 if sucesso else -1.5
            
            if lucro_atual != 0:
                persistir_csv(pd.DataFrame([{'data': hoje_str, 'lucro': lucro_atual}]), EQUITY_LOG)
            pd.concat([old_wk, top_5], ignore_index=True).to_csv(WEEKLY_LOG, index=False)
        else:
            top_5.to_csv(WEEKLY_LOG, index=False)

        # AGORA A FUNÇÃO ESTÁ DEFINIDA E SERÁ CHAMADA CORRETAMENTE
        gerar_dashboard(df_res)
        print(f"Ciclo finalizado. Dashboard salvo em {DASH_IMG}")

if __name__ == "__main__":
    daily_cycle()
