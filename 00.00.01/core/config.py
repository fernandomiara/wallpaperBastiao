import json, os, sys
from pathlib import Path

APPNAME = "WallpaperRotator"

def _base_dir() -> Path:
    # Quando empacotado (--onefile), _MEIPASS aponta para a pasta temporária do bundle.
    # Para a pasta imagens ficar AO LADO DO EXE, usamos a pasta do executável.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # Em desenvolvimento, é a raiz do projeto (…/wallpaper_rotator)
    return Path(__file__).resolve().parent.parent

BASE_DIR = _base_dir()

CONFIG_DIR = Path(os.getenv("APPDATA")) / APPNAME     # configs persistentes do usuário
IMAGES_DIR = BASE_DIR / "imagens"                     # << imagens ao lado do app
CONFIG_FILE = CONFIG_DIR / "config.json"

def ensure_dirs():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)     # cria a pasta imagens se não existir

def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return {"interval_minutes": 5}
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"interval_minutes": 5}

def save_config(cfg: dict):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")