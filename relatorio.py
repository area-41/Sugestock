import pandas as pd
import yfinance as yf
import os
import requests
import urllib.parse
from datetime import datetime, timedelta
from fpdf import FPDF

# CONFIGURAÇÕES
PHONE = os.getenv("WA_PHONE")
API_KEY = os.getenv("WA_API_KEY")

class PDFRelatorio(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Relatorio Diario de Analise Quant', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Pagina {self.page_no()}', 0, 0, 'C')

def enviar_whatsapp(mensagem):
    mensagem_codificada = urllib.parse.quote(mensagem)
    url = f"https://api.callmebot.com/whatsapp.php?phone={PHONE}&text={mensagem_codificada}&apikey={API_KEY}"
    try:
        response = requests.get(url)
        if response.ok:
            print("WhatsApp enviado!")
        else:
            print(f"Erro WhatsApp: {response.status_code}")
    except Exception as e:
        print(f"Falha conexao WhatsApp: {e}")

def gerar_sistema_completo():
    arquivo_log = "historico_previsoes.csv"
    arquivo_img = "dashboard_investimento.png"
    
    if not os.path.exists(arquivo_log):
        print("Arquivo CSV nao encontrado.")
        return

    # 1. Carregar dados
    df = pd.read_csv(arquivo_log)
    df['data'] = pd.to_datetime(df['data'])
    
    # 2. Definir a data mais recente (hoje)
    hoje = df['data'].max()
    
    # 3. Filtrar apenas os dados de HOJE e remover duplicatas de cada ticker
    # Mantemos o 'last' para pegar a última previsão gerada no dia
    df_hoje = df[df['data'] == hoje].drop_duplicates(subset=['ticker'], keep='last')

    # Inicializar PDF
    pdf = PDFRelatorio()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, f"Data da Analise: {hoje.strftime('%d/%m/%Y')}", 0, 1) # Agora 'hoje' existe!
    pdf.ln(5)

    msg_zap = f"*RESUMO QUANTECH - {hoje.strftime('%d/%m/%Y')}*%0A%0A"

    for _, linha in df_hoje.iterrows():
        ticker = linha['ticker']
        try:
            # Tratamento de recomendacao
            rec_raw = str(linha.get('recomendacao', 'MANTER')).upper()
            rec = 'MANTER' if rec_raw == 'NAN' else rec_raw
            
            # Coleta de dados
            hist = yf.Ticker(ticker).history(period="1mo")
            if len(hist) < 2: continue
            
            preco_atual = hist['Close'].iloc[-1]
            var_diaria = ((preco_atual / hist['Close'].iloc[-2]) - 1) * 100
            
            # Bollinger
            ma20 = hist['Close'].rolling(20).mean().iloc[-1]
            std20 = hist['Close'].rolling(20).std().iloc[-1]
            bb_upper, bb_lower = ma20 + (std20 * 2), ma20 - (std20 * 2)
            proximidade_bb = ((preco_atual - bb_lower) / (bb_upper - bb_lower)) * 100
            
            # Estilo PDF por Recomendacao
            if rec == "COMPRA": pdf.set_text_color(0, 128, 0)
            elif rec == "VENDA": pdf.set_text_color(255, 0, 0)
            else: pdf.set_text_color(0, 0, 0)

            pdf.set_font("Arial", 'B', 11)
            pdf.cell(0, 8, f"Ativo: {ticker} | Sugestao: {rec}", 1, 1, 'L')
            
            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Arial", size=9)
            pdf.cell(0, 6, f"Preco: R$ {preco_atual:.2f} | Var Dia: {var_diaria:.2f}%", 0, 1)
            pdf.cell(0, 6, f"Alvo IA: R$ {linha['previsao_ia']:.2f} | Potencial: {linha['potencial_ganho']:.2f}%", 0, 1)
            
            status_bb = "Normal"
            if proximidade_bb > 90: status_bb = "Sobrecomprado"
            elif proximidade_bb < 10: status_bb = "Sobrevendido"
            pdf.cell(0, 6, f"Bollinger: {proximidade_bb:.1f}% ({status_bb})", 0, 1)
            pdf.ln(2)

            # WhatsApp
            emoji = "🟢" if rec == "COMPRA" else "🔴" if rec == "VENDA" else "⚪"
            msg_zap += f"*{ticker}*: {emoji}{rec}%0A"
            msg_zap += f"Preço: R$ {preco_atual:.2f} | Var: {var_diaria:.2f}%25%0A%0A"

        except Exception as e:
            print(f"Erro no ticker {ticker}: {e}")

    # Inserir Grafico no final do PDF se existir
    if os.path.exists(arquivo_img):
        pdf.add_page()
        pdf.set_font("Arial", 'B', 14)
        # 0 = largura total, 10 = altura, 'C' = Centralizado, 1 = pula linha após
        pdf.cell(0, 10, "ANÁLISE PREDITIVA: POTENCIAL DE VALORIZAÇÃO", 0, 1, 'C')
        pdf.image(arquivo_img, x=10, y=30, w=190)

    pdf.output("relatorio_diario.pdf")
    print("PDF Gerado com sucesso!")
    enviar_whatsapp(msg_zap)

if __name__ == "__main__":
    gerar_sistema_completo()