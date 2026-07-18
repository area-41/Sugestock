from dotenv import load_dotenv
load_dotenv()
import os
import smtplib
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# Carrega o .env local se ele existir
base_dir = Path(__file__).resolve().parent
env_path = base_dir / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

def enviar_relatorio_email(df_results, image_path=None):
    """Envia o relatório consolidado do SugeStock por E-mail."""
    smtp_server = "smtp.gmail.com" # Ou o seu provedor de preferência
    smtp_port = 587
    sender_email = os.getenv("EMAIL_REMETENTE")
    receiver_email = os.getenv("EMAIL_DESTINATARIO")
    # Tenta ler EMAIL_PASSWORD (local) ou EMAIL_SENHA_APP (GitHub Actions)
    email_password = os.getenv("EMAIL_PASSWORD") or os.getenv("EMAIL_SENHA_APP")

    if not all([sender_email, receiver_email, email_password]):
        print("Configurações de e-mail ausentes no .env. Ignorando envio.")
        return False

    # Configuração da mensagem
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = f"SugeStock - Relatório Consolidado de Ativos B3"

    # Criando o corpo em HTML com uma tabela formatada dos resultados
    html_table = df_results[['ticker', 'nome', 'preco_atual', 'previsao_ia', 'potencial_ganho', 'recomendacao']].to_html(index=False, classes='table')
    
    body = f"""
    <html>
      <head>
        <style>
          .table {{ border-collapse: collapse; width: 100%; font-family: Arial, sans-serif; }}
          .table td, .table th {{ border: 1px solid #ddd; padding: 8px; }}
          .table tr:nth-child(even){{ background-color: #f2f2f2; }}
          .table th {{ padding-top: 12px; padding-bottom: 12px; text-align: left; background-color: #04AA6D; color: white; }}
        </style>
      </head>
      <body>
        <h2>SugeStock Asset Intelligence Model Engine</h2>
        <p>Olá, o pipeline diário foi executado com sucesso. Abaixo está o resumo das oportunidades detectadas:</p>
        {html_table}
        <br>
        <p><i>O gráfico de performance e o log consolidado foram gerados e estão em anexo.</i></p>
      </body>
    </html>
    """
    msg.attach(MIMEText(body, 'html'))

    # Anexar a imagem do gráfico de performance se ela existir
    if image_path and os.path.exists(image_path):
        with open(image_path, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f"attachment; filename={os.path.basename(image_path)}")
            msg.attach(part)

    # Envio real via SMTP
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, email_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.close()
        print("E-mail enviado com sucesso com o relatório consolidado!")
        return True
    except Exception as e:
        print(f"Erro ao enviar e-mail: {e}")
        return False