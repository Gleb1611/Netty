import ctypes
import io

import mss
from PIL import Image, ImageChops, ImageStat

import config


def grab():
    """Возвращает (картинка PIL, JPEG-байты)."""
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[config.MONITOR])
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    img.thumbnail((config.SCREEN_SIZE, config.SCREEN_SIZE))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return img, buf.getvalue()


def changed(a, b):
    """Заметно ли изменился экран."""
    if a is None:
        return True
    small = [x.convert("L").resize((64, 36)) for x in (a, b)]
    return ImageStat.Stat(ImageChops.difference(*small)).mean[0] > 3


def hide_window(root):
    """Убирает окно из снимков экрана (Windows 10 2004 и новее)."""
    if config.HIDE_FROM_CAPTURE and hasattr(ctypes, "windll"):
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x11)
