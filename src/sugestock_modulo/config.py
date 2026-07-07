import os
import yaml

import os
import yaml

# Encontra a raiz do projeto (duas pastas acima deste arquivo config.py)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")

with open(CONFIG_PATH, "r") as f:
    _config = yaml.safe_load(f)

ACOES_BRASIL = _config["assets"]

# Garante que as pastas de saída sejam criadas na raiz do projeto, não dentro do pacote
MODEL_DIR = os.path.join(BASE_DIR, _config["paths"]["model_dir"])
DATA_LOG = os.path.join(BASE_DIR, _config["paths"]["data_log"])
DASH_IMG = os.path.join(BASE_DIR, _config["paths"]["dash_img"])

WINDOW_SIZE = _config["lstm"]["window_size"]
EPOCHS = _config["lstm"]["epochs"]
BATCH_SIZE = _config["lstm"]["batch_size"]

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN") or _config.get("telegram", {}).get("token")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or _config.get("telegram", {}).get("chat_id")

os.makedirs(MODEL_DIR, exist_ok=True)

class Config:
    def __init__(self, config_path="config.yaml"):
        # Defaults
        self.ativos = {}
        self.model_dir = "models"
        self.data_log = "historico_previsoes.csv"
        self.dash_img = "dashboard_investimento.png"
        self.telegram_token = os.getenv("TELEGRAM_TOKEN", "")
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "")

        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                if data:
                    self.ativos = data.get('ativos', {})
                    
                    telegram_cfg = data.get('telegram', {})
                    if telegram_cfg.get('token') and not self.telegram_token:
                        self.telegram_token = telegram_cfg.get('token')
                    if telegram_cfg.get('chat_id') and not self.telegram_chat_id:
                        self.telegram_chat_id = telegram_cfg.get('chat_id')
                    
                    diretorios = data.get('diretorios', {})
                    self.model_dir = diretorios.get('models', self.model_dir)
                    self.data_log = diretorios.get('data_log', self.data_log)
                    self.dash_img = diretorios.get('dash_img', self.dash_img)
        
        os.makedirs(self.model_dir, exist_ok=True)