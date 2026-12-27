import io

import mss
from PIL import Image

import config


def grab():
    """Снимок монитора в виде уменьшенного JPEG."""
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[config.MONITOR])
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return buf.getvalue()