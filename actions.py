import ctypes
import os
import webbrowser
from urllib.parse import quote_plus

APPS = {"блокнот": "notepad.exe", "калькулятор": "calc.exe",
        "жена": "steam://rungameid/3339420"}
KEYS = {"громче": 0xAF, "тише": 0xAE, "без звука": 0xAD,
        "пауза": 0xB3, "следующий трек": 0xB0}


def open_app(name: str) -> str:
    """Открыть программу.

    Args:
        name: блокнот, калькулятор или жена
    """
    if name not in APPS:
        return "Такой программы нет в списке"
    os.startfile(APPS[name])
    return "Открыто: " + name


def search_web(query: str) -> str:
    """Найти что-то в интернете, открыв поиск в браузере.

    Args:
        query: поисковый запрос
    """
    webbrowser.open("https://www.google.com/search?q=" + quote_plus(query))
    return "Поиск открыт"


def media(command: str) -> str:
    """Управлять звуком и плеером.

    Args:
        command: громче, тише, без звука, пауза или следующий трек
    """
    if command not in KEYS:
        return "Нет такой команды"
    ctypes.windll.user32.keybd_event(KEYS[command], 0, 0, 0)
    ctypes.windll.user32.keybd_event(KEYS[command], 0, 2, 0)
    return "Сделано: " + command


TOOLS = [open_app, search_web, media]


def run(name, args):
    for tool in TOOLS:
        if tool.__name__ == name:
            try:
                return tool(**args)
            except Exception as e:
                return f"Не получилось: {e}"
    return "Нет такого действия"

def command(text):
    """Выполняет команду вида !тише. Возвращает итог или None, если это не команда."""
    if not text.startswith("!"):
        return None
    cmd = text[1:].strip().lower()
    word, _, arg = cmd.partition(" ")
    if cmd in ("громче", "тише"):
        for _ in range(5):  # около 10 процентов
            result = media(cmd)
        return result
    if cmd in KEYS:
        return media(cmd)
    if word == "открой":
        return run("open_app", {"name": "жена" if arg == "жену" else arg})
    if word == "найди" and arg:
        return run("search_web", {"query": arg})
    return "Нет такой команды"