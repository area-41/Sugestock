import pandas as pd
import yfinance as yf
import os
import matplotlib
matplotlib.use('Agg') # OBRIGATÓRIO para rodar no GitHub Actions sem erro de interface
import matplotlib.pyplot as plt
from datetime import datetime
from fpdf import FPDF
import pytz

# Configuração de data e timezone
SP_TZ = pytz.timezone('America/Sao_Paulo')
# Pega a data e hora atual do sistema respeitando o fuso horário de SP
DATA_HOJE = datetime.now(SP_TZ)

class PDFAvancado(FPDF):
    def header(self):
        if self.page_no() == 1:
            self.set_fill_color(31, 73, 125)
            self.rect(0, 0, 210, 40, 'F')
            self.set_text_color(255, 255, 255)
            self.set_font('Arial', 'B', 18)
            self.cell(0, 20, 'RELATÓRIO ESTRATÉGICO DE INVESTIMENTOS', 0, 1, 'C')
            self.set_font('Arial', 'I', 10)
            self.cell(0, -5, f'Data da Análise: {DATA_HOJE.strftime("%d/%m/%Y")}', 0, 1, 'C')
            self.ln(20)

    def footer(self):
        # Posiciona a 1,5 cm do fim da página
        self.set_y(-20)
        
        # Linha decorativa fina
        self.set_draw_color(31, 73, 125) # Mesmo tom de azul do cabeçalho
        self.set_line_width(0.3)
        self.line(10, self.get_y(), 200, self.get_y())
        
        self.ln(2)
        
        # Dados do Criador
        self.set_font('Arial', 'B', 8)
        self.set_text_color(50, 50, 50)
        # Substitua os campos abaixo pelos seus dados reais
        info_criador = "Victor Marques | Análise de Big Data e ML | github.com/area-41"
        self.cell(0, 5, info_criador, 0, 1, 'C')
        
        # Paginação e Identificação do Sistema
        self.set_font('Arial', 'I', 7)
        self.set_text_color(128, 128, 128)
        self.cell(0, 5, f'Página {self.page_no()} | Relatório gerado by SugeStock', 0, 0, 'C')

def obter_dados_profundos(ticker):
    try:
        t = yf.Ticker(ticker)
        ibov = yf.Ticker("^BVSP")
        hist = t.history(period="1y")
        hist_ibov = ibov.history(period="1y")
        if len(hist) < 200: return None
        
        hist['MA50'] = hist['Close'].rolling(50).mean()
        hist['MA200'] = hist['Close'].rolling(200).mean()
        ma20 = hist['Close'].rolling(20).mean()
        std20 = hist['Close'].rolling(20).std()
        hist['Upper'] = ma20 + (std20 * 2)
        hist['Lower'] = ma20 - (std20 * 2)

        rent_abs = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1) * 100
        rent_ibov = ((hist_ibov['Close'].iloc[-1] / hist_ibov['Close'].iloc[0]) - 1) * 100
        total_divs = t.dividends[t.dividends.index > (DATA_HOJE - pd.Timedelta(days=365))].sum()

        return {
            'hist': hist, 'nome': t.info.get('longName', ticker),
            'rent_abs': rent_abs, 'alpha': rent_abs - rent_ibov, 'total_divs': total_divs
        }
    except: return None

def gerar_relatorio_avancado():
    arquivo_log = "historico_previsoes.csv"
    if not os.path.exists(arquivo_log): return
    
    df = pd.read_csv(arquivo_log)
    
    # --- CORREÇÃO DA DUPLICIDADE ---
    # 1. Converte para datetime e remove a hora (deixa apenas a data)
    df['data'] = pd.to_datetime(df['data']).dt.date
    ultima_data = df['data'].max()
    
    # 2. Filtra pela última data e remove duplicatas de Ticker garantindo apenas 1 linha por ativo
    df_hoje = df[df['data'] == ultima_data].drop_duplicates(subset=['ticker'], keep='last')
    # -------------------------------

    pdf = PDFAvancado()
    pdf.add_page()
    
    for _, linha in df_hoje.iterrows():
        ticker = linha['ticker']
        potencial = linha['potencial_ganho']

        try:
            dados = obter_dados_profundos(ticker)
            if not dados: continue
            
            if pdf.get_y() > 170: pdf.add_page()
            
            pdf.set_fill_color(245, 245, 245)
            pdf.set_font("Arial", '', 10)
            pdf.cell(18, 10, "ANÁLISE: ", 0, 0, 'L', fill=True)
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(22, 10, f"{ticker}", 0, 0, 'L', fill=True)
            pdf.set_font("Arial", '', 10)
            pdf.cell(0, 10, f"- {dados['nome']}", 0, 1, 'L', fill=True)
            
            pdf.ln(1)
            pdf.set_font("Arial", '', 9)
            pdf.write(8, "Rent. Absoluta: ")
            pdf.set_font("Arial", 'B', 9)
            pdf.write(8, f"{dados['rent_abs']:.2f}% (12m)   ")
            pdf.set_font("Arial", '', 9)
            pdf.write(8, "Alpha vs IBOV: ")
            pdf.set_font("Arial", 'B', 9)
            pdf.write(8, f"{dados['alpha']:+.2f}%   ")
            pdf.set_font("Arial", '', 9)
            pdf.write(8, "Potencial IA: ")
            pdf.set_font("Arial", 'B', 9)
            pdf.set_text_color(*(0, 100, 0) if potencial > 0 else (150, 0, 0))
            pdf.write(8, f"{potencial:+.2f}%")
            pdf.set_text_color(0, 0, 0)
            pdf.ln(8)
            
            plot_df = dados['hist'].tail(130)
            plt.figure(figsize=(11, 4))
            plt.plot(plot_df.index, plot_df['Close'], color='black', linewidth=1.5, label='Preço', zorder=5)
            plt.plot(plot_df.index, plot_df['Upper'], color='silver', linestyle='--', linewidth=0.8, label='Bollinger')
            plt.plot(plot_df.index, plot_df['Lower'], color='silver', linestyle='--', linewidth=0.8)
            plt.fill_between(plot_df.index, plot_df['Lower'], plot_df['Upper'], color='lightgray', alpha=0.15)
            plt.plot(plot_df.index, plot_df['MA50'], color='royalblue', linewidth=1, label='MM50')
            plt.plot(plot_df.index, plot_df['MA200'], color='darkorange', linewidth=1.3, label='MM200')
            
            ax = plt.gca()
            for s in ax.spines.values(): s.set_visible(False)
            ax.tick_params(axis='both', colors='#888888', labelsize=8)
            plt.grid(True, axis='y', linestyle='-', alpha=0.1)
            plt.legend(loc='upper left', fontsize=7, frameon=False)
            
            tmp_img = f"tmp_{ticker}.png"
            plt.savefig(tmp_img, dpi=110, bbox_inches='tight', transparent=True)
            plt.close()
            
            pdf.image(tmp_img, x=5, y=pdf.get_y(), w=200)
            pdf.set_y(pdf.get_y() + 85)
            os.remove(tmp_img)

            pdf.set_font("Arial", '', 9)
            pdf.write(6, "Total Proventos (12m): ")
            pdf.set_font("Arial", 'B', 9)
            pdf.write(6, f"R$ {dados['total_divs']:.2f}")
            pdf.ln(12)
            

        except Exception as e:
            print(f"Erro no ticker {ticker}: {e}")

    

    nome_final = f"relatorios/INVEST_INTEGRADO_{DATA_HOJE.strftime('%d_%m_%Y')}.pdf"
    if not os.path.exists("relatorios"): os.makedirs("relatorios")
    pdf.output(nome_final)
    print(f"Relatório gerado em: {nome_final}")

if __name__ == "__main__":
    gerar_relatorio_avancado()