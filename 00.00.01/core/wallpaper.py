import ctypes, os, glob
from pathlib import Path
from .config import IMAGES_DIR

SPI_SETDESKWALLPAPER = 20
SPIF_UPDATEINIFILE = 0x1
SPIF_SENDWININICHANGE = 0x2

def ensure_fill_style():
    # "Preencher"
    os.system(r'reg add "HKCU\Control Panel\Desktop" /v WallpaperStyle /t REG_SZ /d 10 /f >nul')
    os.system(r'reg add "HKCU\Control Panel\Desktop" /v TileWallpaper   /t REG_SZ /d 0  /f >nul')

def set_wallpaper(path: str):
    ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, path, SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE
    )

def list_images() -> list[str]:
    files = []
    for pat in ("*.jpg","*.jpeg","*.png","*.bmp"):
        files += glob.glob(str(IMAGES_DIR / pat))
    return sorted(files)
