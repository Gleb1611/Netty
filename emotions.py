import re

# начала слов, меняй на свои
LIKES = ["комплимент", "умниц", "красив", "мил", "игр", "котик", "пицц", "извин", "прости"]
DISLIKES = ["скучн", "тупая", "глуп", "замолч", "уборк", "работ", "другая нейросет", "алис"]
SAD = ["грустн", "плохо", "обидно", "устал", "одиноко", "расстро"]

mood = 0
care = False


def _has(text, stems):
    return any(re.search(r"\b" + re.escape(s), text) for s in stems)


def update(text, change=True):
    """Возвращает добавку к характеру; change=False не трогает настроение."""
    global mood, care
    if change:
        low = text.lower()
        care = _has(low, SAD)
        delta = 2 * (_has(low, LIKES) - _has(low, DISLIKES))
        if delta:
            mood = max(-3, min(3, mood + delta))
        elif mood:
            mood += -1 if mood > 0 else 1

    if care:
        state = "Собеседнику плохо: будь мягкой и заботливой, без подколов."
    elif mood >= 2:
        state = "Ты в восторге: болтай оживлённо и ласково дразни."
    elif mood <= -2:
        state = "Ты надулась: отвечай коротко, капризно и колко."
    else:
        state = "Настроение обычное: ленивое и ехидное."
    return (f"\n\nТы любишь комплименты, игры, котиков и пиццу. Не любишь скуку, "
            f"уборку, работу и когда хвалят других помощников.\nСейчас: {state}")


def ssml(text):
    if care:
        rate, pitch = "slow", "medium"
    elif mood >= 2:
        rate, pitch = "fast", "high"
    elif mood <= -2:
        rate, pitch = "slow", "low"
    else:
        rate, pitch = "medium", "medium"
    return f'<speak><prosody rate="{rate}" pitch="{pitch}">{text}</prosody></speak>'


def reset():
    global mood, care
    mood, care = 0, False