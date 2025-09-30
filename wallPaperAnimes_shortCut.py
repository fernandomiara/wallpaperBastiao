import ctypes, os, random, time, sys, glob, subprocess
from pathlib import Path

# ======== Win32 consts =========
SPI_SETDESKWALLPAPER   = 20
SPIF_UPDATEINIFILE     = 0x1
SPIF_SENDWININICHANGE  = 0x2

MUTEX_NAME = "Global\\OnePieceWallpaperMutex"  # evita rodar duas instâncias

# ======== Util ========
def resource_path(*parts) -> Path:
    """ Caminho para recursos empacotados (PyInstaller) ou pasta do script. """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base.joinpath(*parts)

def get_executable_path() -> str:
    """ No exe do PyInstaller, sys.executable aponta para o próprio .exe. """
    return sys.executable if getattr(sys, "frozen", False) else str(Path(__file__).resolve())

def startup_folder() -> Path:
    return Path(os.getenv("APPDATA")) / r"Microsoft\Windows\Start Menu\Programs\Startup"

def ensure_single_instance() -> bool:
    """ Retorna True se esta for a única instância; False se já houver outra. """
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    last_error = kernel32.GetLastError()
    # ERROR_ALREADY_EXISTS = 183
    return last_error != 183

# ======== Atalho em Startup (via PowerShell, sem registro) ========
def ensure_startup_shortcut():
    """
    Cria um atalho (.lnk) na pasta Startup apontando para este executável.
    Não toca no Registro. Não requer admin.
    """
    exe = get_executable_path()
    lnk = startup_folder() / "One Piece Wallpaper.lnk"
    if lnk.exists():
        return

    # Cria a pasta Startup se não existir (geralmente já existe)
    lnk.parent.mkdir(parents=True, exist_ok=True)

    # PowerShell COM WScript.Shell para criar o .lnk
    # (evita dependências como pywin32)
    ps = rf"""
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut('{str(lnk).replace("'", "''")}')
$Shortcut.TargetPath = '{exe.replace("'", "''")}'
$Shortcut.WorkingDirectory = '{Path(exe).parent.as_posix().replace("'", "''")}'
$Shortcut.IconLocation = '{exe.replace("'", "''")},0'
$Shortcut.Save()
"""
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], capture_output=True, text=True)

# ======== Wallpaper ========
def ensure_fill_style():
    # WallpaperStyle=10 (Preencher), TileWallpaper=0 (sem repetir)
    os.system(r'reg add "HKCU\Control Panel\Desktop" /v WallpaperStyle /t REG_SZ /d 10 /f >nul')
    os.system(r'reg add "HKCU\Control Panel\Desktop" /v TileWallpaper   /t REG_SZ /d 0  /f >nul')

def set_wallpaper(path: str):
    ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, path, SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE
    )

def list_packaged_images() -> list[str]:
    # usa pasta "imagens/" embutida
    assets_dir = resource_path("imagens")
    patterns = ["*.jpg", "*.jpeg", "*.png", "*.bmp"]
    files = []
    for pat in patterns:
        files += glob.glob(str(assets_dir / pat))
    return files

# ======== App ========
def main(interval_minutes: int = 5):
    # evita duas instâncias
    if not ensure_single_instance():
        return

    # cria o atalho no Startup (apenas 1ª vez)
    try:
        ensure_startup_shortcut()
    except Exception:
        # falhou? segue sem travar o app
        pass

    ensure_fill_style()
    imgs = list_packaged_images()
    if not imgs:
        return

    while True:
        random.shuffle(imgs)
        for img in imgs:
            set_wallpaper(os.path.abspath(img))
            time.sleep(interval_minutes * 60)

if __name__ == "__main__":
    main(interval_minutes=5)