import threading, time, random, os
from .wallpaper import ensure_fill_style, set_wallpaper, list_images

class WallpaperWorker(threading.Thread):
    def __init__(self, stop_event: threading.Event, interval_minutes_getter, apply_event: threading.Event):
        super().__init__(daemon=True)
        self.stop_event = stop_event
        self.interval_minutes_getter = interval_minutes_getter
        self.apply_event = apply_event

    def run(self):
        ensure_fill_style()
        while not self.stop_event.is_set():
            imgs = list_images()
            if not imgs:
                time.sleep(2); continue
            random.shuffle(imgs)
            for img in imgs:
                if self.stop_event.is_set(): return
                set_wallpaper(os.path.abspath(img))
                waited = 0.0
                interval = max(1, int(self.interval_minutes_getter())) * 60.0
                while waited < interval:
                    if self.stop_event.is_set(): return
                    if self.apply_event.is_set():
                        self.apply_event.clear()
                        break
                    time.sleep(0.5); waited += 0.5