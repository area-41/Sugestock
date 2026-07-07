import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from sugestock_modulo.config import DASH_IMG

def gerar_grafico_performance(df_res: pd.DataFrame):
    if df_res.empty: return
    hoje_str = datetime.now().strftime('%d/%m/%Y')
    df_sorted = df_res.sort_values(by='potencial_ganho', ascending=False)
    
    plt.figure(figsize=(10, 5))
    colors = ['#2ecc71' if x > 0 else '#e74c3c' for x in df_sorted['potencial_ganho']]
    plt.bar(df_sorted['ticker'].apply(lambda x: x.split('.')[0]), df_sorted['potencial_ganho'], color=colors)
    plt.title(f"SugeStock: Potencial de Valorização por Ativo - {hoje_str}")
    plt.ylabel("% Esperado da IA")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(DASH_IMG)
    plt.close()