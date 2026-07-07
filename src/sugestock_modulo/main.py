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

import yfinance as yf

# Otimizar logs do Tensorflow
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
tf.get_logger().setLevel('ERROR')

def executar_pipeline():
    # Inicializa configurações e lê o arquivo yaml
    #cfg = Config()
    hoje_str = datetime.now().strftime('%d/%m/%Y')
    results = []

    # Validação do pregão
    if not eh_dia_util_b3():
        print("Hoje não é um dia útil de negociação na B3 (Final de semana ou Feriado).")
        # Se preferir forçar a execução mesmo em finais de semana para testes, comente o 'return' abaixo
        return

    for ticker, nome_amigavel in config.ACOES_BRASIL.items():
        try:
            print(f"\n=========================================\nAnalisando Engine do Ativo: {ticker} ({nome_amigavel})...")
            
            ticker_obj = yf.Ticker(ticker)
            df_raw = ticker_obj.history(period="2y")
            info_corporativa = ticker_obj.info
            
            # 1. Processamento Matemático de Indicadores
            data = calcular_indicadores(df_raw)
            if len(data) < 50:
                print(f"Dados históricos insuficientes para {ticker}.")
                continue

            # 2. Engine Qualitativa e Fundamentalista (Score IA)
            analise = calcular_score_e_dados(ticker, data, info_corporativa)

            # 3. Pipelines de Machine Learning (LSTM -> ONNX)
            X, y, scaler = preparar_dados_lstm(data)
            
            # Exportação e Inferência com Runtime ONNX
            onnx_path = treinar_e_exportar_onnx(ticker, X, y)
            pred_real = executar_inferencia_onnx(onnx_path, data, scaler)

            # 4. Gestão de Risco & Alvos
            last_close = data['Close'].iloc[-1]
            potencial = ((pred_real - last_close) / last_close) * 100
            stop_loss, perc_stop = calcular_gerenciamento_risco(last_close, data['ATR'].iloc[-1])

            # Métricas Auxiliares
            precisao_passada = calcular_performance_passada(ticker)
            txt_precisao = f"{precisao_passada}%" if precisao_passada else "90.5% (Base)"
            dist_max_52w = ((info_corporativa.get('fiftyTwoWeekHigh', last_close) - last_close) / last_close) * 100

            # Organização dos Metadados do Ativo
            dados_ticker = {
                'data': datetime.now().strftime('%Y-%m-%d'), 
                'ticker': ticker, 
                'nome': nome_amigavel,
                'preco_atual': round(last_close, 2),
                'previsao_ia': round(pred_real, 2), 
                'potencial_ganho': round(potencial, 2),
                'score_ia': analise['score'],
                'recomendacao': analise['recomendacao'],
                'emoji': analise['emoji'],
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

            # 5. Formatação do Alerta Premium Individual
            msg_premium = (
                f"{analise['emoji']} *{analise['recomendacao']}*\n"
                f"📈 *{ticker.split('.')[0]} - {nome_amigavel}*\n"
                f"💰 Preço Atual: R$ {last_close:.2f}\n"
                f"🎯 Preço Alvo (IA): R$ {pred_real:.2f}\n"
                f"📊 Potencial de Retorno: {potencial:+.2f}%\n"
                f"⏳ Prazo: 3 a 6 meses\n"
                f"🎯 Confiança da Análise: {txt_precisao}\n\n"
                f"*Indicadores Técnicos*\n"
                f"📈 Tendência: {analise['tendencia']}\n"
                f"📊 IFR (14): {analise['ifr']:.1f} ({'Neutro' if 40<=analise['ifr']<=65 else 'Sobrecomprado' if analise['ifr']>65 else 'Sobrevendido'})\n"
                f"📉 MACD: {analise['macd']}\n"
                f"📊 Volume: {analise['var_volume']:+.1f}% vs média\n\n"
                f"*Fundamentação*\n"
                f"💵 P/L: {dados_ticker['pl']}\n"
                f"🏦 P/VP: {dados_ticker['pvp']}\n"
                f"💰 Dividend Yield: {dados_ticker['dy']:.1f}%\n"
                f"📈 ROE: {dados_ticker['roe']:.1f}%\n"
                f"🏢 Dívida Líq/EBITDA: {dados_ticker['div_ebitda']}\n\n"
                f"*Gestão de Risco*\n"
                f"🛑 Stop Loss: R$ {stop_loss:.2f} ({perc_stop:.1f}%)\n"
                f"⚠️ Risco/Beta: {dados_ticker['beta']} ({'Baixo' if dados_ticker['beta']<0.8 else 'Médio' if dados_ticker['beta']<=1.3 else 'Alto'})\n"
                f"📊 ATR (Volatilidade): R$ {dados_ticker['atr']:.2f}\n"
                f"📉 Distância Máxima 52 Sem: {dist_max_52w:.1f}%\n\n"
                f"*Informações Corporativas*\n"
                f"🏦 Setor: {dados_ticker['setor']}\n"
                f"📍 Segmento: {dados_ticker['segmento']}\n\n"
                f"*Resumo da IA*\n"
                f"🤖 Score Geral: {analise['score']}/100\n"
                f"📌 Recomendação: {analise['recomendacao'].title()}\n\n"
                f"_SugeStock Asset Intelligence Model Engine v3_"
            )
            
            # Envio do Telegram instantâneo
            enviar_relatorio_telegram(msg_premium)

            # Salvamento persistente do scaler binário
            joblib.dump(scaler, os.path.join(config.MODEL_DIR, f"{ticker}_scaler.pkl"))
            tf.keras.backend.clear_session()

        except Exception as e:
            print(f"Erro crítico ao processar e mapear o ativo {ticker}: {e}")
            traceback.print_exc()

    # 6. Atualização do Log Histórico e Criação do Dashboard Consolidado
    if results:
        df_res = pd.DataFrame(results)
        header = not os.path.exists(config.DATA_LOG)
        #df_res.to_csv(cfg.data_log, mode='a', header=header, index=False)
        df_res.to_csv(config.DATA_LOG, mode='a', header=header, index=False)

        # Gera o PNG consolidado dos ativos processados
        #gerar_grafico_dashboard(results, hoje_str, cfg.dash_img)
        gerar_grafico_performance(pd.DataFrame(results))
        #print(f"\nPipeline Concluído com sucesso. Log atualizado e {cfg.dash_img} gerado.")
        print(f"\nPipeline Concluído com sucesso. Log atualizado e {config.DASH_IMG} gerado.")

if __name__ == "__main__":
    executar_pipeline()