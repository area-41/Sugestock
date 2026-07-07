import os
import requests
from sugestock_modulo.config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

def enviar_relatorio_telegram(msg_formatada: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID: return
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", 
        data={"chat_id": TELEGRAM_CHAT_ID, "text": msg_formatada, "parse_mode": "Markdown"}
    )

def enviar_dashboard_telegram(caminho_dashboard: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID or not os.path.exists(caminho_dashboard): return
    with open(caminho_dashboard, 'rb') as photo:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto", 
            data={'chat_id': TELEGRAM_CHAT_ID}, files={'photo': photo}
        )