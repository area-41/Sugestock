import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta

def gerar_analise_detalhada(arquivo_log="historico_previsoes.csv"):
    try:
        df = pd.read_csv(arquivo_log)
        df['data'] = pd.to_datetime(df['data'])
        hoje = df['data'].max()
        
        print(f"\n===== RELATÓRIO DE DESEMPENHO ({hoje.strftime('%d/%m/%Y')}) =====")
        
        tickers = df['ticker'].unique()
        
        for ticker in tickers:
            # Filtrar dados da ação específica
            dados_ticker = df[df['ticker'] == ticker].sort_values('data')
            if dados_ticker.empty: continue
            
            # 1. Variação Diária (Último fechamento vs Penúltimo)
            info_atual = yf.Ticker(ticker).history(period="2d")
            if len(info_atual) >= 2:
                var_diaria = ((info_atual['Close'].iloc[-1] / info_atual['Close'].iloc[-2]) - 1) * 100
            else:
                var_diaria = 0.0

            # 2. Desempenho Mensal (Aproximado últimos 30 dias)
            data_mes_passado = hoje - timedelta(days=30)
            df_mes = dados_ticker[dados_ticker['data'] >= data_mes_passado]
            
            if not df_mes.empty:
                preco_inicio = df_mes['preco_atual'].iloc[0]
                preco_fim = df_mes['preco_atual'].iloc[-1]
                perf_mensal = ((preco_fim / preco_inicio) - 1) * 100
            else:
                perf_mensal = 0.0

            # 3. Proximidade com Bollinger (Usando dados atuais do Yahoo Finance)
            # Precisamos recalcular os indicadores para o preço de agora
            hist = yf.Ticker(ticker).history(period="1mo")
            ma20 = hist['Close'].rolling(20).mean().iloc[-1]
            std20 = hist['Close'].rolling(20).std().iloc[-1]
            bb_upper = ma20 + (std20 * 2)
            bb_lower = ma20 - (std20 * 2)
            preco_atual = hist['Close'].iloc[-1]
            
            # Cálculo de proximidade (0% = Banda Inferior, 100% = Banda Superior)
            proximidade_bb = ((preco_atual - bb_lower) / (bb_upper - bb_lower)) * 100

            # Output formatado
            print(f"\nATIVO: {ticker}")
            print(f"  > Var. Diária: {var_diaria:>6.2f}%")
            print(f"  > Perf. Mensal: {perf_mensal:>5.2f}%")
            print(f"  > Posicionamento Bollinger: {proximidade_bb:.1f}%")
            
            if proximidade_bb > 90:
                print("    [!] Alerta: Sobrecomprado (Próximo à Banda Superior)")
            elif proximidade_bb < 10:
                print("    [!] Alerta: Sobrevendido (Próximo à Banda Inferior)")
            else:
                print("    [-] Tendência: Dentro da normalidade")

    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")

if __name__ == "__main__":
    gerar_analise_detalhada()
