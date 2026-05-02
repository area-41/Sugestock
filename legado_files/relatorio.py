import pandas as pd
import yfinance as yf
import os
import requests
import urllib.parse
import matplotlib.pyplot as plt
from datetime import datetime
from fpdf import FPDF

# CONFIGURAÇÕES
PHONE = os.getenv("WA_PHONE")
API_KEY = os.getenv("WA_API_KEY")

class PDFRelatorio(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Relatorio Diario de Analise Quant', 0, 1, 'C')
        self.ln(10)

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
    arquivo_img_dash = "dashboard_investimento.png"
    
    # Criar pasta de relatórios se não existir
    pasta_output = "relatorios"
    if not os.path.exists(pasta_output):
        os.makedirs(pasta_output)

    if not os.path.exists(arquivo_log):
        print("Arquivo CSV nao encontrado.")
        return

    df = pd.read_csv(arquivo_log)
    df['data'] = pd.to_datetime(df['data'])
    hoje = df['data'].max()
    df_hoje = df[df['data'] == hoje].drop_duplicates(subset=['ticker'], keep='last')

    # Definir nome do arquivo com a data
    data_str = hoje.strftime('%d_%m_%Y')
    nome_pdf = os.path.join(pasta_output, f"relatorio_{data_str}.pdf")

    pdf = PDFRelatorio()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, f"Data da Analise: {hoje.strftime('%d/%m/%Y')}", 0, 1, 'L')
    pdf.ln(10)

    msg_zap = f"*RESUMO QUANTECH - {hoje.strftime('%d/%m/%Y')}*%0A"
    msg_zap += f"Arquivo: relatorio_{data_str}.pdf%0A%0A"

    for _, linha in df_hoje.iterrows():
        ticker = linha['ticker']
        try:
            rec_raw = str(linha.get('recomendacao', 'MANTER')).upper()
            rec = 'MANTER' if rec_raw == 'NAN' else rec_raw
            emoji = "🟢" if rec == "COMPRA" else "🔴" if rec == "VENDA" else "⚪"
            
            hist = yf.Ticker(ticker).history(period="1y")
            if len(hist) < 200: continue
            
            # Cálculos Técnicos
            hist['MA20'] = hist['Close'].rolling(20).mean()
            hist['MA50'] = hist['Close'].rolling(50).mean()
            hist['MA200'] = hist['Close'].rolling(200).mean()
            std20 = hist['Close'].rolling(20).std()
            hist['Upper'] = hist['MA20'] + (std20 * 2)
            hist['Lower'] = hist['MA20'] - (std20 * 2)

            plot_df = hist.tail(120) 

            # Gráfico
            plt.figure(figsize=(7, 3.5))
            plt.plot(plot_df.index, plot_df['Close'], label='Preço', color='black', linewidth=1.2)
            plt.plot(plot_df.index, plot_df['Upper'], color='gray', linestyle=':', alpha=0.4, label='Bands')
            plt.plot(plot_df.index, plot_df['Lower'], color='gray', linestyle=':', alpha=0.4)
            plt.fill_between(plot_df.index, plot_df['Lower'], plot_df['Upper'], color='gray', alpha=0.05)
            plt.plot(plot_df.index, plot_df['MA50'], label='MM50', color='blue', linewidth=1)
            plt.plot(plot_df.index, plot_df['MA200'], label='MM200', color='orange', linewidth=1.5)
            
            plt.title(f"Análise Técnica: {ticker}", fontsize=11, fontweight='bold', pad=15)
            plt.legend(fontsize=8, loc='best')
            plt.grid(True, linestyle='--', alpha=0.3)
            plt.tight_layout()
            
            tmp_img = f"tmp_{ticker}.png"
            plt.savefig(tmp_img, dpi=110)
            plt.close()

            if pdf.get_y() > 160: 
                pdf.add_page()

            if rec == "COMPRA": pdf.set_text_color(0, 100, 0)
            elif rec == "VENDA": pdf.set_text_color(150, 0, 0)
            else: pdf.set_text_color(0, 0, 0)

            pdf.set_font("Arial", 'B', 14)
            pdf.cell(0, 10, f"{ticker} | Sugestao: {rec}", 0, 1, 'L')
            
            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Arial", size=10)
            pdf.ln(2)
            pdf.cell(0, 6, f"   > Ultimo Preco: R$ {plot_df['Close'].iloc[-1]:.2f}", 0, 1)
            pdf.cell(0, 6, f"   > Alvo Estimado IA: R$ {linha['previsao_ia']:.2f} ({linha['potencial_ganho']:.2f}%)", 0, 1)
            
            pdf.ln(5)
            pdf.image(tmp_img, x=25, y=pdf.get_y(), w=160)
            pdf.set_y(pdf.get_y() + 85) 
            pdf.ln(15)
            
            os.remove(tmp_img)
            msg_zap += f"*{ticker}*: {emoji}{rec} ({linha['potencial_ganho']:.1f}%25)%0A"

        except Exception as e:
            print(f"Erro no ticker {ticker}: {e}")

    # Dashboard Final
    if os.path.exists(arquivo_img_dash):
        pdf.add_page()
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 20, "RESUMO DE POTENCIAL DA CARTEIRA", 0, 1, 'C')
        pdf.ln(10)
        pdf.image(arquivo_img_dash, x=10, y=pdf.get_y(), w=190)

    # Salva com o nome dinâmico
    pdf.output(nome_pdf)
    print(f"Relatorio {nome_pdf} gerado com sucesso!")
    enviar_whatsapp(msg_zap)

if __name__ == "__main__":
    gerar_sistema_completo()