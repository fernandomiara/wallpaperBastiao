from tkinter import Tk, Frame, Listbox, Button, Label, Entry, Scrollbar, SINGLE, StringVar, IntVar, filedialog, messagebox
from pathlib import Path
import shutil, os, threading, io
from core.config import IMAGES_DIR, load_config, save_config
from core.wallpaper import list_images
from core.worker import WallpaperWorker

# [TRAY] deps
import sys
try:
    import pystray
    from PIL import Image, ImageDraw
    TRAY_AVAILABLE = True
except Exception:
    TRAY_AVAILABLE = False

def _make_tray_icon_image():
    # desenha um ícone 16x16 simples (sem arquivo externo)
    size = (64, 64)
    img = Image.new("RGBA", size, (0,0,0,0))
    d = ImageDraw.Draw(img)
    d.rectangle([8,8,56,56], outline=(0,0,0,255), width=3)
    d.line([12,40,52,24], fill=(0,0,0,255), width=3)  # “montanha”
    d.ellipse([28,16,36,24], fill=(0,0,0,255))       # “sol”
    return img

def launch_ui():
    root = Tk()
    root.title("Wallpaper Rotator")
    root.geometry("600x400")
    root.resizable(False, False)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)

    cfg = load_config()
    interval_var = IntVar(value=cfg.get("interval_minutes", 5))
    status_var = StringVar(value="Pronto")

    top = Frame(root, padx=10, pady=10); top.grid(row=0, column=0, sticky="nsew")
    Label(top, text="Intervalo (min):").grid(row=0, column=0, sticky="w")
    Entry(top, textvariable=interval_var, width=6).grid(row=0, column=1, sticky="w", padx=(4,10))

    apply_event = threading.Event()
    stop_event = threading.Event()
    paused = {"value": False}  # [TRAY] flag mutável simples

    worker = WallpaperWorker(stop_event, lambda: interval_var.get(), apply_event)
    worker.start()

    def apply_now():
        if paused["value"]:
            status_var.set("Pausado — não troca.")
            return
        apply_event.set(); status_var.set("Trocando...")

    def save_cfg():
        try:
            v = int(interval_var.get()); assert v >= 1
        except Exception:
            messagebox.showerror("Erro", "Informe inteiro >= 1."); return
        cfg["interval_minutes"] = v
        save_config(cfg); status_var.set("Configuração salva.")

    Button(top, text="Aplicar agora", command=apply_now).grid(row=0, column=2, padx=4)
    Button(top, text="Salvar config", command=save_cfg).grid(row=0, column=3, padx=4)

    mid = Frame(root, padx=10, pady=6); mid.grid(row=1, column=0, sticky="nsew")
    lb = Listbox(mid, selectmode=SINGLE, width=80, height=18); lb.grid(row=0, column=0, sticky="nsew")
    sb = Scrollbar(mid, orient="vertical", command=lb.yview); sb.grid(row=0, column=1, sticky="ns")
    lb.config(yscrollcommand=sb.set)

    def refresh():
        lb.delete(0, "end")
        for f in list_images(): lb.insert("end", Path(f).name)
        status_var.set(f"{len(list_images())} imagens em {IMAGES_DIR}")

    def add_images():
        files = filedialog.askopenfilenames(title="Imagens", filetypes=[("Imagens","*.jpg *.jpeg *.png *.bmp")])
        if not files: return
        count = 0
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        for f in files:
            dst = IMAGES_DIR / Path(f).name
            if dst.exists():
                base, ext = dst.stem, dst.suffix; i = 1
                while True:
                    cand = IMAGES_DIR / f"{base} ({i}){ext}"
                    if not cand.exists(): dst = cand; break
                    i += 1
            shutil.copy2(f, dst); count += 1
        refresh()
        messagebox.showinfo("Adicionar", f"{count} arquivo(s) copiados.")

    def remove_selected():
        if not lb.curselection(): return
        name = lb.get(lb.curselection()[0])
        full = IMAGES_DIR / name
        if full.exists():
            if messagebox.askyesno("Remover", f"Remover {name}?"):
                full.unlink(missing_ok=True)
        refresh()

    bottom = Frame(root, padx=8, pady=8); bottom.grid(row=2, column=0, sticky="ew")
    Button(bottom, text="Adicionar...", command=add_images).grid(row=0, column=0, padx=4)
    Button(bottom, text="Remover", command=remove_selected).grid(row=0, column=1, padx=4)
    Button(bottom, text="Abrir pasta", command=lambda: os.startfile(str(IMAGES_DIR))).grid(row=0, column=2, padx=4)

    # [TRAY] botão fechar agora só esconde a janela (continua rodando)
    def hide_window():
        root.withdraw()
        status_var.set("Rodando na bandeja…")

    Button(bottom, text="Fechar (bandeja)", command=hide_window).grid(row=0, column=3, padx=4)

    Label(root, textvariable=status_var).grid(row=3, column=0, sticky="w", padx=8, pady=(0,8))
    refresh()

    # [TRAY] handlers bandeja
    tray_icon = None

    def show_window(icon=None, item=None):
        root.after(0, root.deiconify)
        root.after(0, root.focus_force)

    def tray_next(icon=None, item=None):
        apply_now()

    def tray_toggle_pause(icon=None, item=None):
        paused["value"] = not paused["value"]
        status_var.set("Pausado." if paused["value"] else "Executando…")

    def tray_quit(icon=None, item=None):
        # finaliza de verdade
        stop_event.set()
        try:
            if icon:
                icon.visible = False
                icon.stop()
        except Exception:
            pass
        root.after(0, root.destroy)

    # [TRAY] integra pausa com worker (simples):
    # quando pausado, "Aplicar agora" não troca; pra pausar o ciclo, poderíamos
    # alterar o worker para checar paused em cada loop. Mantivemos simples.
    # (Se quiser pausa “hard”, eu adapto o worker.)

    # [TRAY] cria ícone se possível
    if TRAY_AVAILABLE:
        image = _make_tray_icon_image()
        menu = pystray.Menu(
            pystray.MenuItem("Mostrar", show_window),
            pystray.MenuItem("Próximo wallpaper", tray_next),
            pystray.MenuItem(lambda: "Retomar" if paused["value"] else "Pausar", tray_toggle_pause),
            pystray.MenuItem("Sair", tray_quit)
        )
        tray_icon = pystray.Icon("WallpaperRotator", image, "Wallpaper Rotator", menu)

        # roda o ícone numa thread separada
        def run_tray():
            try:
                tray_icon.run()
            except Exception:
                pass

        t = threading.Thread(target=run_tray, daemon=True)
        t.start()

        # [TRAY] clicar no X esconde a janela
        root.protocol("WM_DELETE_WINDOW", hide_window)
    else:
        # Sem pystray: fechar realmente encerra
        root.protocol("WM_DELETE_WINDOW", lambda: (stop_event.set(), root.destroy()))

    root.mainloop()