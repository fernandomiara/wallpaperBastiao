import os, subprocess
from pathlib import Path

SHORTCUT_NAME = "WallpaperRotator.lnk"

def _startup_folder() -> Path:
    return Path(os.getenv("APPDATA")) / r"Microsoft\Windows\Start Menu\Programs\Startup"

def _exe_path() -> str:
    import sys
    # Se empacotado, é o .exe; se em dev, aponta para o python.exe + app.py
    if getattr(sys, "frozen", False):
        return sys.executable
    return str(Path(sys.executable).resolve())  # python.exe; atalhos em dev são opcionais

def _working_dir() -> str:
    import sys
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve().parent)
    # Em dev: diretório do app.py
    return str(Path(__file__).resolve().parents[1])

def ensure_startup_shortcut():
    lnk = _startup_folder() / SHORTCUT_NAME
    if lnk.exists(): return
    target = _exe_path()
    workdir = _working_dir()

    # Se em dev (não-frozen), podemos criar um atalho que chama o python com app.py?
    # Para simplificar o usuário final, o autostart é mais relevante no .exe.
    # Ainda assim, criamos com o executável atual.
    ps = rf"""
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut('{str(lnk).replace("'", "''")}')
$Shortcut.TargetPath = '{target.replace("'", "''")}'
$Shortcut.WorkingDirectory = '{workdir.replace("'", "''")}'
$Shortcut.IconLocation = '{target.replace("'", "''")},0'
$Shortcut.Save()
"""
    subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-Command", ps],
                   capture_output=True, text=True)