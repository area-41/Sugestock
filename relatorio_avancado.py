import pandas as pd
import yfinance as yf
import os
import matplotlib.pyplot as plt
from datetime import datetime
from fpdf import FPDF
import pytz

# Configuração para evitar erros de Timezone com yfinance
SP_TZ = pytz.timezone('America/Sao_Paulo')

class PDFAvancado(FPDF):
    def header(self):
        if self.page_no() == 1:
            self.set_fill_color(31, 73, 125)
            self.rect(0, 0, 210, 40, 'F')
            self.set_text_color(255, 255, 255)
            self.set_font('Arial', 'B', 18)
            self.cell(0, 20, 'RELATÓRIO ESTRATÉGICO DE INVESTIMENTOS', 0, 1, 'C')
            self.set_font('Arial', 'I', 10)
            self.cell(0, -5, f'Data da Análise: {datetime.now().strftime("%d/%m/%Y")}', 0, 1, 'C')
            self.ln(20)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Página {self.page_no()} | Inteligência Sugestock Quant', 0, 0, 'C')

def obter_dados_profundos(ticker):
    t = yf.Ticker(ticker)
    ibov = yf.Ticker("^BVSP")
    
    hist = t.history(period="1y")
    hist_ibov = ibov.history(period="1y")
    
    if len(hist) < 200: return None
    
    hist['MA50'] = hist['Close'].rolling(50).mean()
    hist['MA200'] = hist['Close'].rolling(200).mean()
    std20 = hist['Close'].rolling(20).std()
    ma20 = hist['Close'].rolling(20).mean()
    hist['Upper'] = ma20 + (std20 * 2)
    hist['Lower'] = ma20 - (std20 * 2)

    rent_abs = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1) * 100
    rent_ibov = ((hist_ibov['Close'].iloc[-1] / hist_ibov['Close'].iloc[0]) - 1) * 100
    rent_relativa = rent_abs - rent_ibov

    agora_tz = datetime.now(SP_TZ)
    limite_ano = agora_tz - pd.Timedelta(days=365)
    divs = t.dividends
    divs_ano = divs[divs.index > limite_ano]
    total_divs = divs_ano.sum()

    return {
        'hist': hist,
        'nome': t.info.get('longName', ticker),
        'rent_abs': rent_abs,
        'alpha': rent_relativa,
        'total_divs': total_divs,
        'ultimos_divs': divs_ano.tail(3)
    }

def gerar_relatorio_avancado():
    arquivo_log = "historico_previsoes.csv"
    if not os.path.exists(arquivo_log): return
    
    df = pd.read_csv(arquivo_log)
    df['data'] = pd.to_datetime(df['data'])
    hoje = df['data'].max()
    df_hoje = df[df['data'] == hoje].drop_duplicates(subset=['ticker'])

    pdf = PDFAvancado()
    pdf.add_page()
    
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, "1. Panorama e Contexto de Mercado", 0, 1)
    pdf.set_font("Arial", '', 10)
    pdf.multi_cell(0, 6, "Análise profunda combinando técnica, rentabilidade relativa e potencial preditivo da IA.")
    pdf.ln(5)

    lista_potenciais = []

    # 2. Loop de Ativos
    for _, linha in df_hoje.iterrows():
        ticker = linha['ticker']
        potencial = linha['potencial_ganho']
        lista_potenciais.append({'ticker': ticker, 'potencial': potencial})

        try:
            dados = obter_dados_profundos(ticker)
            if not dados: continue
            
            if pdf.get_y() > 175: pdf.add_page()
            
            pdf.set_fill_color(240, 240, 240)
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(0, 10, f"ANÁLISE INTEGRADA: {ticker} - {dados['nome']}", 1, 1, 'L', fill=True)
            
            pdf.set_font("Arial", '', 10)
            pdf.ln(2)
            pdf.cell(65, 8, f"Rent. Absoluta: {dados['rent_abs']:.2f}%", 0, 0)
            pdf.cell(65, 8, f"Alpha vs IBOV: {dados['alpha']:+.2f}%", 0, 0)
            
            # Destaque para o Potencial de Valorização
            pdf.set_font("Arial", 'B', 10)
            cor_pot = (0, 100, 0) if potencial > 0 else (150, 0, 0)
            pdf.set_text_color(*cor_pot)
            pdf.cell(60, 8, f"Potencial IA: {potencial:+.2f}%", 0, 1)
            pdf.set_text_color(0, 0, 0)
            
            # Gráfico Técnico
            plot_df = dados['hist'].tail(120)
            plt.figure(figsize=(7, 3.5))
            plt.plot(plot_df.index, plot_df['Close'], color='black', linewidth=1.5, label='Preço')
            plt.plot(plot_df.index, plot_df['Upper'], color='gray', linestyle=':', alpha=0.3)
            plt.plot(plot_df.index, plot_df['Lower'], color='gray', linestyle=':', alpha=0.3)
            plt.fill_between(plot_df.index, plot_df['Lower'], plot_df['Upper'], color='gray', alpha=0.05)
            plt.plot(plot_df.index, plot_df['MA50'], color='blue', linewidth=1, label='MM50')
            plt.plot(plot_df.index, plot_df['MA200'], color='orange', linewidth=1.5, label='MM200')
            plt.title(f"Técnico: {ticker}")
            plt.grid(True, alpha=0.2)
            
            tmp_img = f"tmp_{ticker}.png"
            plt.savefig(tmp_img, dpi=100)
            plt.close()
            
            pdf.image(tmp_img, x=25, y=pdf.get_y(), w=160)
            pdf.set_y(pdf.get_y() + 85)
            os.remove(tmp_img)

            # Proventos
            pdf.set_font("Arial", 'B', 9)
            pdf.cell(0, 6, f"Proventos (12m): R$ {dados['total_divs']:.2f}", 0, 1)
            pdf.ln(10)

        except Exception as e:
            print(f"Erro no ticker {ticker}: {e}")

    # --- NOVO: GRÁFICO DE BARRAS FINAL ---
    pdf.add_page()
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 15, "RESUMO PREDITIVO: POTENCIAL DE VALORIZAÇÃO PRÓXIMA SEMANA", 0, 1, 'C')
    pdf.ln(5)

    df_potencial = pd.DataFrame(lista_potenciais).sort_values(by='potencial', ascending=False)
    
    plt.figure(figsize=(10, 6))
    cores = ['#2ecc71' if x > 0 else '#e74c3c' for x in df_potencial['potencial']]
    bars = plt.bar(df_potencial['ticker'], df_potencial['potencial'], color=cores)
    plt.axhline(0, color='black', linewidth=0.8)
    plt.title(f"Previsão de Potencial de Valorização - {hoje.strftime('%d/%m/%Y')}", fontsize=12)
    plt.ylabel("Potencial (%)")
    plt.xticks(rotation=45)
    plt.grid(axis='y', linestyle='--', alpha=0.6)
    
    # Adiciona rótulos nas barras
    for bar in bars:
        yval = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2, yval if yval > 0 else yval - 0.5, 
                 f'{yval:.1f}%', ha='center', va='bottom' if yval > 0 else 'top', fontweight='bold')

    plt.tight_layout()
    tmp_barras = "resumo_potencial.png"
    plt.savefig(tmp_barras, dpi=120)
    plt.close()

    pdf.image(tmp_barras, x=10, y=pdf.get_y(), w=190)
    os.remove(tmp_barras)

    # Output final
    data_rel = hoje.strftime('%d_%m_%Y')
    if not os.path.exists("relatorios"): os.makedirs("relatorios")
    nome_final = f"relatorios/INVEST_INTEGRADO_{data_rel}.pdf"
    pdf.output(nome_final)
    print(f"Relatório Integrado gerado com sucesso em pdf: {nome_final}")

if __name__ == "__main__":
    gerar_relatorio_avancado()