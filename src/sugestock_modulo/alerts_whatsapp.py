import os
from twilio.rest import Client

def send_whatsapp_alert(ticker, suggestion, sentiment, title, api_key=None, phone=None):
    """
    Envia alertas de mercado utilizando a API do Twilio WhatsApp.
    Nota: api_key e phone foram mantidos na assinatura para não quebrar o main.py,
    mas agora usamos as credenciais do Twilio injetadas no ambiente.
    """
    # Captura os secrets do Twilio
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_whatsapp = os.getenv("TWILIO_PHONE_NUMBER") # Ex: 'whatsapp:+14155238886'
    to_whatsapp = os.getenv("USER_PHONE_NUMBER")     # Seu número (Ex: 'whatsapp:+554198380198')

    if not all([account_sid, auth_token, from_whatsapp, to_whatsapp]):
        print("Credenciais do Twilio ausentes no ambiente.")
        return False

    # Garante que os números estão no formato exigido pelo Twilio (começando com 'whatsapp:')
    if not from_whatsapp.startswith("whatsapp:"):
        from_whatsapp = f"whatsapp:{from_whatsapp}"
    if not to_whatsapp.startswith("whatsapp:"):
        to_whatsapp = f"whatsapp:{to_whatsapp}"

    # Formata o emoji de acordo com o sinal
    emoji = "🟢" if suggestion == "BUY" else "🔴" if suggestion == "SELL" else "⚪"

    # Monta o corpo da mensagem
    message_body = (
        f"{emoji} *ALERTA DE MERCADO: {suggestion}*\n\n"
        f"Ativo: {ticker}\n"
        f"Sentimento: {sentiment:+.2f}\n"
        f"Notícia: {title}\n\n"
        f"_BS3 News Agent Bot_"
    )

    try:
        client = Client(account_sid, auth_token)
        message = client.messages.create(
            body=message_body,
            from_=from_whatsapp,
            to=to_whatsapp
        )
        print(f"WhatsApp enviado via Twilio! SID: {message.sid}")
        return True
    except Exception as e:
        print(f"Erro ao enviar mensagem via Twilio: {e}")
        return False