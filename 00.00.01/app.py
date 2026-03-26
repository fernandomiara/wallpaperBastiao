from core.singleton import ensure_single_instance
from core.config import ensure_dirs
from core.startup import ensure_startup_shortcut
from ui.main_window import launch_ui

def main():
    if not ensure_single_instance():
        print("O aplicativo já está em execução.")
        return
    ensure_dirs()
    try:
        ensure_startup_shortcut()
    except Exception:
        pass
    launch_ui()

if __name__ == "__main__":
    main()