import os
import requests
from pathlib import Path
from dotenv import load_dotenv

# Carrega o .env local se ele existir
base_dir = Path(__file__).resolve().parent.parent.parent
env_path = base_dir / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

def enviar_mensagem_telegram(texto: str) -> bool:
    """Função simples para disparar mensagem via API do Telegram."""
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not token or not chat_id:
        print("Erro: Configurações do Telegram ausentes no ambiente (.env ou export).")
        return False
        
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": texto,
        "parse_mode": "Markdown"  # Permite formatações simples como *negrito*
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("Mensagem enviada com sucesso ao Telegram!")
            return True
        else:
            print(f"Falha no Telegram. Status: {response.status_code}, Resposta: {response.text}")
            return False
    except Exception as e:
        print(f"Erro ao conectar com a API do Telegram: {e}")
        return False

def testar_disparo_telegram():
    print("Inicializando teste de envio do Telegram...")
    
    # Mensagem mockada simulando um alerta do SugeStock
    mensagem_teste = (
        "*SugeStock Bot - Teste de Alerta*\n\n"
        "Ativo: `ITSA4.SA`\n"
        "Preço Atual: R$ 10,25\n"
        "Previsão LSTM: R$ 11,80\n"
        "Recomendação: *COMPRA*"
    )
    
    enviar_mensagem_telegram(mensagem_teste)

if __name__ == "__main__":
    testar_disparo_telegram()