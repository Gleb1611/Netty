import queue
import threading
import tkinter as tk
from tkinter.scrolledtext import ScrolledText

from PIL import ImageTk

import brain
import config
import screen
import voice

BG, PANEL, TEXT = "#1e1b2e", "#2a2640", "#ece9f7"
FONT = ("Segoe UI", 11)

events = queue.Queue()
busy = True
idle = 0
last_img = None

root = tk.Tk()
root.title(f"{config.NAME}: общение")
root.geometry("960x640")
root.minsize(760, 420)
root.configure(bg=BG)

status = tk.StringVar(value="Загружаюсь…")
seen_text = tk.StringVar(value="Включи «Экран» или нажми «Посмотреть».")
use_voice = tk.BooleanVar(value=True)
use_screen = tk.BooleanVar(value=False)


def check(parent, label, var):
    tk.Checkbutton(parent, text=label, variable=var, bg=BG, fg=TEXT,
                   selectcolor=PANEL, activebackground=BG,
                   activeforeground=TEXT).pack(side="right", padx=4)


top = tk.Frame(root, bg=BG)
top.pack(fill="x", padx=10, pady=(10, 0))
tk.Label(top, textvariable=status, bg=BG, fg=TEXT, font=FONT).pack(side="left")
reset_btn = tk.Button(top, text="Забыть всё")
reset_btn.pack(side="right")
look_btn = tk.Button(top, text="Посмотреть")
look_btn.pack(side="right", padx=4)
check(top, "Голос", use_voice)
check(top, "Экран", use_screen)

bottom = tk.Frame(root, bg=BG)
bottom.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
send_btn = tk.Button(bottom, text="Отправить")
send_btn.pack(side="right", padx=(8, 0))
entry = tk.Entry(bottom, font=FONT, bg=PANEL, fg=TEXT,
                 insertbackground=TEXT, relief="flat")
entry.pack(side="left", fill="x", expand=True, ipady=6)

side = tk.Frame(root, bg=PANEL, width=360)
side.pack(side="right", fill="y", padx=(0, 10), pady=10)
side.pack_propagate(False)
tk.Label(side, text="Что она видит", bg=PANEL, fg=TEXT,
         font=FONT).pack(pady=8)
preview = tk.Label(side, bg=PANEL)
preview.pack()
tk.Label(side, textvariable=seen_text, bg=PANEL, fg=TEXT, wraplength=340,
         justify="left", font=("Segoe UI", 10)).pack(padx=8, pady=8, anchor="w")

chat = ScrolledText(root, wrap="word", font=FONT, bg=PANEL, fg=TEXT,
                    relief="flat", padx=10, pady=10, state="disabled")
chat.pack(fill="both", expand=True, padx=10, pady=10)
for tag, color in (("me", "#8fd3ff"), ("bot", "#ff9ecb"), ("err", "#ffb36b")):
    chat.tag_config(tag, foreground=color)


def show(who, text, tag):
    chat.config(state="normal")
    chat.insert("end", f"{who}: ", tag)
    chat.insert("end", text + "\n\n")
    chat.config(state="disabled")
    chat.see("end")


def set_busy(value):
    global busy
    busy = value
    for button in (send_btn, look_btn, reset_btn):
        button.config(state="disabled" if value else "normal")


def job(text, look, speak_it, auto):
    """text пустой: комментарий экрана. auto: по таймеру."""
    global last_img
    try:
        seen = ""
        if look:
            img, jpeg = screen.grab()
            if auto and not screen.changed(last_img, img):
                events.put(("done", None))
                return
            last_img = img
            events.put(("image", img))
            events.put(("status", "Смотрит на экран…"))
            seen = brain.see(jpeg)
            events.put(("seen", seen))
        events.put(("status", "Думает…"))
        reply = (brain.ask(text, seen, allow_actions=True) if text
                 else brain.comment(seen))
        events.put(("reply", reply))
        if speak_it:
            events.put(("status", "Говорит…"))
            voice.speak(reply)
    except Exception as e:
        events.put(("error", str(e)))
    events.put(("done", None))


def start(text="", look=False, auto=False):
    global idle
    idle = 0
    set_busy(True)
    threading.Thread(target=job, args=(text, look, use_voice.get(), auto),
                     daemon=True).start()


def send(_event=None):
    text = entry.get().strip()
    if busy or not text:
        return
    entry.delete(0, "end")
    show("Ты", text, "me")
    start(text, look=use_screen.get() and not text.startswith("!"))


def reset():
    brain.reset()
    chat.config(state="normal")
    chat.delete("1.0", "end")
    chat.config(state="disabled")


def poll():
    while not events.empty():
        kind, data = events.get()
        if kind == "reply":
            show(config.NAME, data, "bot")
        elif kind == "error":
            show("Ошибка", data, "err")
        elif kind == "status":
            status.set(data)
        elif kind == "seen":
            seen_text.set(data)
        elif kind == "image":
            thumb = data.copy()
            thumb.thumbnail((340, 340))
            preview.image = ImageTk.PhotoImage(thumb)  # держим ссылку
            preview.config(image=preview.image)
        else:
            set_busy(False)
            status.set("Напиши что-нибудь")
    root.after(100, poll)


def tick():
    global idle
    idle = idle + 1 if use_screen.get() and not busy else 0
    if idle >= config.SCREEN_INTERVAL:
        start(look=True, auto=True)
    root.after(1000, tick)


def preload():
    for part in (brain.warmup, voice.warmup):
        try:
            part()
        except Exception as e:
            events.put(("error", str(e)))
    events.put(("done", None))


send_btn.config(command=send)
look_btn.config(command=lambda: start(look=True))
reset_btn.config(command=reset)
entry.bind("<Return>", send)
entry.focus()
screen.hide_window(root)
set_busy(True)
threading.Thread(target=preload, daemon=True).start()
poll()
tick()
root.mainloop()
