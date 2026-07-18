from dotenv import load_dotenv
load_dotenv() # Isso precisa rodar antes de chamar executar_pipeline()
import os
import pandas as pd
import joblib
import traceback
from datetime import datetime
import tensorflow as tf

# Imports da estrutura de pacotes
from sugestock_modulo import config
from sugestock_modulo.utils import eh_dia_util_b3
from sugestock_modulo.indicators import calcular_indicadores
from sugestock_modulo.scoring import calcular_score_e_dados
from sugestock_modulo.risk import calcular_performance_passada, calcular_gerenciamento_risco
from sugestock_modulo.models import preparar_dados_lstm, treinar_e_exportar_onnx, executar_inferencia_onnx
from sugestock_modulo.telegram_bot import enviar_relatorio_telegram, enviar_dashboard_telegram
from sugestock_modulo.dashboard import gerar_grafico_performance
from sugestock_modulo.alerts_email import enviar_relatorio_email # <--- NOVO IMPORT

import yfinance as yf

# Otimizar logs do Tensorflow
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
tf.get_logger().setLevel('ERROR')

def executar_pipeline():
    hoje_str = datetime.now().strftime('%d/%m/%Y')
    results = []

    if not eh_dia_util_b3():
        print("Hoje não é um dia útil de negociação na B3 (Final de semana ou Feriado).")
        return

    for ticker, nome_amigavel in config.ACOES_BRASIL.items():
        try:
            print(f"\n=========================================\nAnalisando Engine do Ativo: {ticker} ({nome_amigavel})...")
            
            ticker_obj = yf.Ticker(ticker)
            df_raw = ticker_obj.history(period="2y")
            info_corporativa = ticker_obj.info
            
            data = calcular_indicadores(df_raw)
            if len(data) < 50:
                print(f"Dados históricos insuficientes para {ticker}.")
                continue

            analise = calcular_score_e_dados(ticker, data, info_corporativa)

            X, y, scaler = preparar_dados_lstm(data)
            onnx_path = treinar_e_exportar_onnx(ticker, X, y)
            pred_real = executar_inferencia_onnx(onnx_path, data, scaler)

            last_close = data['Close'].iloc[-1]
            potencial = ((pred_real - last_close) / last_close) * 100
            stop_loss, perc_stop = calcular_gerenciamento_risco(last_close, data['ATR'].iloc[-1])

            precisao_passada = calcular_performance_passada(ticker)
            txt_precisao = f"{precisao_passada}%" if precisao_passada else "90.5% (Base)"
            dist_max_52w = ((info_corporativa.get('fiftyTwoWeekHigh', last_close) - last_close) / last_close) * 100

            # CORREÇÃO DE LOGICA: Ajusta a recomendação e o emoji baseando-se no potencial real calculado pela IA
            if potencial > 5.0:
                rec_real = "COMPRA"
                emoji_real = "🟢"
            elif potencial < 0.0:
                rec_real = "VENDA"
                emoji_real = "🔴"
            else:
                rec_real = "MANTER"
                emoji_real = "🟡"

            dados_ticker = {
                'data': datetime.now().strftime('%Y-%m-%d'), 
                'ticker': ticker, 
                'nome': nome_amigavel,
                'preco_atual': round(last_close, 2),
                'previsao_ia': round(pred_real, 2), 
                'potencial_ganho': round(potencial, 2),
                'score_ia': analise['score'],
                'recomendacao': rec_real,     # Atribuindo a recomendação alinhada
                'emoji': emoji_real,           # Atribuindo o emoji alinhado
                'tendencia': analise['tendencia'],
                'ifr': round(analise['ifr'], 1),
                'macd': analise['macd'],
                'volume_var': round(analise['var_volume'], 1),
                'pl': round(analise['pl'], 2) if analise['pl'] else 0.0,
                'pvp': round(analise['pvp'], 2) if analise['pvp'] else 0.0,
                'dy': round(analise['dy'], 2),
                'roe': round(analise['roe'], 2),
                'div_ebitda': round(analise['div_ebitda'], 2) if analise['div_ebitda'] else 0.0,
                'beta': round(analise['beta'], 2) if analise['beta'] else 1.0,
                'atr': round(data['ATR'].iloc[-1], 2),
                'stop_loss': stop_loss,
                'perc_stop': perc_stop,
                'setor': info_corporativa.get('sector', 'N/A'),
                'segmento': info_corporativa.get('industry', 'N/A')
            }
            results.append(dados_ticker)

            joblib.dump(scaler, os.path.join(config.MODEL_DIR, f"{ticker}_scaler.pkl"))
            tf.keras.backend.clear_session()

        except Exception as e:
            print(f"Erro crítico ao processar e mapear o ativo {ticker}: {e}")
            traceback.print_exc()

    # 6. Processamento Pós-Loop (Fora do laço for dos ativos)
    if results:
        # Cria o DataFrame consolidado
        df_res = pd.DataFrame(results)
        
        # ORDENAÇÃO: Ordena do maior potencial de ganho para o menor (decrescente)
        df_res = df_res.sort_values(by='potencial_ganho', ascending=False)
        
        # Salva no arquivo de log histórico
        header = not os.path.exists(config.DATA_LOG)
        df_res.to_csv(config.DATA_LOG, mode='a', header=header, index=False)

        # Gera o gráfico consolidado
        gerar_grafico_performance(df_res)

        # CONSOLIDAÇÃO DO TELEGRAM: Monta uma única mensagem limpa com o ranking
        msg_consolidada = f"🤖 *SugeStock* - {hoje_str}\n\n"
        
        for _, row in df_res.iterrows():
            # Define o rótulo e o sinal correto com base no potencial_ganho
            potencial = row['potencial_ganho']
            if potencial >= 0:
                linha_potencial = f"Potencial de Alta: +{potencial:.2f}%"
            else:
                # abs() transforma o valor negativo em positivo (absoluto)
                linha_potencial = f"Potencial de Baixa: {abs(potencial):.2f}%"

            msg_consolidada += (
                f"{row['emoji']} *{row['recomendacao']}*\n"
                f"*{row['ticker'].split('.')[0]} - {row['nome']}*\n"
                f"Preço Atual: R$ {row['preco_atual']:.2f}\n"
                f"Preço Alvo (IA): R$ {row['previsao_ia']:.2f}\n"
                f"{linha_potencial}\n" # Injeta a linha calculada dinamicamente
                f"Prazo: 3 a 6 meses\n"
                f"🔹🔹🔹🔹🔹🔹🔹🔹🔹🔹🔹🔹🔹\n"
            )
        
        
        msg_consolidada += "\n_SugeStock Asset Intelligence Model Engine v3_"
        
        # Dispara apenas UMA vez para o Telegram com todos os ativos ordenados
        print("\nEnviando bloco de dados consolidado para o Telegram...")
        enviar_relatorio_telegram(msg_consolidada)
        
        # DISPARO DO E-MAIL: Enviando os resultados ordenados
        print("\nDespachando relatório consolidado por E-mail...")
        enviar_relatorio_email(df_results=df_res, image_path=config.DASH_IMG)
        
        print(f"\nPipeline Concluído com sucesso. Log atualizado e {config.DASH_IMG} gerado.")

if __name__ == "__main__":
    executar_pipeline()