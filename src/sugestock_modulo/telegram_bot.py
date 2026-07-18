import os
import requests

def enviar_relatorio_telegram(msg_formatada: str):
    # Lendo direto do os.getenv para garantir que pegue o load_dotenv() do main.py
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not token or not chat_id:
        print("⚠️ Telegram ignorado: TELEGRAM_TOKEN ou TELEGRAM_CHAT_ID não configurados no ambiente.")
        return False
        
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    
    try:
        response = requests.post(
            url, 
            data={"chat_id": chat_id, "text": msg_formatada, "parse_mode": "Markdown"}
        )
        res_json = response.json()
        
        if response.status_code == 200 and res_json.get("ok"):
            print("⚡ Relatório enviado com sucesso para o Telegram!")
            return True
        else:
            print(f"❌ Erro na API do Telegram: {res_json}")
            return False
    except Exception as e:
        print(f"❌ Falha de conexão com o Telegram: {e}")
        return False

def enviar_dashboard_telegram(caminho_dashboard: str):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not token or not chat_id or not os.path.exists(caminho_dashboard): 
        print("⚠️ Envio de foto do Telegram ignorado (Configurações ausentes ou imagem não encontrada).")
        return False
        
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    
    try:
        with open(caminho_dashboard, 'rb') as photo:
            response = requests.post(url, data={'chat_id': chat_id}, files={'photo': photo})
            return response.status_code == 200
    except Exception as e:
        print(f"❌ Falha ao enviar imagem para o Telegram: {e}")
        return False

# import os
# import requests
# from sugestock_modulo.config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

# def enviar_relatorio_telegram(msg_formatada: str):
#     if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID: return
#     requests.post(
#         f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", 
#         data={"chat_id": TELEGRAM_CHAT_ID, "text": msg_formatada, "parse_mode": "Markdown"}
#     )

# def enviar_dashboard_telegram(caminho_dashboard: str):
#     if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID or not os.path.exists(caminho_dashboard): return
#     with open(caminho_dashboard, 'rb') as photo:
#         requests.post(
#             f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto", 
#             data={'chat_id': TELEGRAM_CHAT_ID}, files={'photo': photo}
#         )