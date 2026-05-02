import os
from twilio.rest import Client
from datetime import datetime
import pytz

def enviar_alerta_whatsapp():
    # Configurações de fuso horário
    SP_TZ = pytz.timezone('America/Sao_Paulo')
    agora = datetime.now(SP_TZ).strftime('%d/%m/%Y às %H:%M')

    # Credenciais via Variáveis de Ambiente (Secrets)
    account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
    from_whatsapp = os.environ.get('TWILIO_PHONE_NUMBER') # ex: 'whatsapp:+14155238886'
    to_whatsapp = os.environ.get('USER_PHONE_NUMBER')     # ex: 'whatsapp:+5511999999999'
    repo_url = os.environ.get('GITHUB_REPOSITORY_URL')    # URL do seu repo

    client = Client(account_sid, auth_token)

    # Mensagem formatada
    corpo_mensagem = (
        f"🚀 *SugeStock: Relatório Gerado!*\n\n"
        f"A análise quantitativa de hoje ({agora}) foi concluída com sucesso.\n\n"
        f"📂 *Acesse o PDF aqui:* \n{repo_url}/tree/main/relatorios\n\n"
        f" _Inteligência Sugestock Quant_ "
    )

    try:
        message = client.messages.create(
            body=corpo_mensagem,
            from_=from_whatsapp,
            to=to_whatsapp
        )
        print(f"Alerta enviado com sucesso! SID: {message.sid}")
    except Exception as e:
        print(f"Erro ao enviar WhatsApp: {e}")

if __name__ == "__main__":
    enviar_alerta_whatsapp()