import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Importa a função de envio que criamos no seu módulo
from src.sugestock_modulo.alerts_email import enviar_relatorio_email

# Carrega o .env local se ele existir
base_dir = Path(__file__).resolve().parent
env_path = base_dir / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

def testar_disparo_email():
    print("Inicializando teste de envio de e-mail...")

    # 1. Mock de dados simplificado para a tabela do e-mail
    dados_mock = [
        {
            'ticker': 'ITSA4.SA',
            'nome': 'Itaúsa',
            'preco_atual': 10.25,
            'previsao_ia': 11.80,
            'potencial_ganho': 15.12,
            'recomendacao': 'BUY'
        },
        {
            'ticker': 'VALE3.SA',
            'nome': 'Vale',
            'preco_atual': 62.50,
            'previsao_ia': 61.00,
            'potencial_ganho': -2.40,
            'recomendacao': 'HOLD'
        }
    ]
    df_teste = pd.DataFrame(dados_mock)

    # 2. Localiza o gráfico existente na sua raiz
    caminho_grafico = base_dir / '/workspaces/Sugestock/dashboard_investimento.png'
    
    if not caminho_grafico.exists():
        print(f"Aviso: '{caminho_grafico.name}' não encontrado na raiz. O e-mail irá sem anexo.")
        caminho_grafico = None
    else:
        print(f"Gráfico encontrado: {caminho_grafico}")

    # 3. Executa o disparo
    print("Tentando enviar e-mail via SMTP...")
    sucesso = enviar_relatorio_email(df_results=df_teste, image_path=str(caminho_grafico) if caminho_grafico else None)

    if sucesso:
        print("Sucesso! Verifique a sua caixa de entrada (e a pasta de Spam/Lixo Eletrônico).")
    else:
        print("Falha no envio. Verifique se exportou as variáveis ou se a Senha de App está correta.")

if __name__ == "__main__":
    testar_disparo_email()