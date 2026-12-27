import os
import re
import tempfile
import time

import config
import emotions

PTH = "models/voice.pth"
INDEX = "models/voice.index"
PITCH = 0          # выше: 2…6, ниже: -2…-6
DEVICE = "cuda:0"  # не хватает видеопамяти: "cpu:0"
RATE = 48000
_tts = _rvc = None


def _load():
    global _tts, _rvc
    import torch
    from rvc_python.infer import RVCInference

    here = os.path.dirname(os.path.abspath(__file__))
    tts, _ = torch.hub.load("snakers4/silero-models", "silero_tts",
                            language="ru", speaker="v4_ru", trust_repo=True)
    rvc = RVCInference(device=DEVICE)
    rvc.load_model(os.path.join(here, PTH), version="v2",
                   index_path=os.path.join(here, INDEX))
    rvc.set_params(f0method="pm", f0up_key=PITCH, index_rate=0.5)
    _tts, _rvc = tts, rvc

from num2words import num2words

LATIN = dict(zip("abcdefghijklmnopqrstuvwxyz",
    ["а","б","к","д","е","ф","г","х","и","дж","к","л","м",
     "н","о","п","к","р","с","т","у","в","в","кс","и","з"]))


def _number(m):
    raw = m.group().replace(",", ".")
    return num2words(float(raw) if "." in raw else int(raw), lang="ru")


def normalize(text):
    text = text.replace("%", " процентов")
    text = re.sub(r"\d+(?:[.,]\d+)?", _number, text)
    text = re.sub(r"[a-z]", lambda m: LATIN[m.group()], text.lower())
    return re.sub(r"[^а-яё .,!?;:—–-]", "", text)[:800]

def _synth(clean):
    from scipy.io import wavfile

    start = time.time()
    audio = _tts.apply_tts(ssml_text=emotions.ssml(clean),
                           speaker=config.VOICE, sample_rate=RATE)
    silero = time.time() - start
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, "in.wav"), os.path.join(tmp, "out.wav")
        wavfile.write(src, RATE, audio.numpy())
        _rvc.infer_file(src, dst)
        rate, out = wavfile.read(dst)
    print(f"Silero {silero:.1f} с, RVC {time.time() - start - silero:.1f} с")
    return out, rate


def speak(text):
    import sounddevice as sd

    if _rvc is None:
        _load()
    for part in re.split(r"(?<=[.!?…])\s+", text):
        clean = normalize(part)
        if re.search(r"[а-яё]", clean):
            out, rate = _synth(clean)  # пока играет предыдущая фраза
            sd.wait()
            sd.play(out, rate)
    sd.wait()

def warmup():
    if _rvc is None:
        _load()
    _synth("привет")  # подгружает hubert и rmvpe/pm без звука