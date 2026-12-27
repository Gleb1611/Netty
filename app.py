import queue
import threading
import tkinter as tk
from tkinter.scrolledtext import ScrolledText

import brain
import config
import voice
import screen

BG, PANEL, TEXT, ME, BOT = "#1e1b2e", "#2a2640", "#ece9f7", "#8fd3ff", "#ff9ecb"
FONT = ("Segoe UI", 11)

events = queue.Queue()  # фоновый поток -> окно
busy = False

root = tk.Tk()
root.title(f"{config.NAME}: проверка общения")
root.geometry("560x640")
root.minsize(380, 360)
root.configure(bg=BG)

status = tk.StringVar(value="Напиши что-нибудь")
use_voice = tk.BooleanVar(value=True)

top = tk.Frame(root, bg=BG)
top.pack(fill="x", padx=10, pady=(10, 0))
tk.Label(top, textvariable=status, bg=BG, fg=TEXT, font=FONT).pack(side="left")
reset_btn = tk.Button(top, text="Очистить чат")
reset_btn.pack(side="right")
tk.Checkbutton(top, text="Голос", variable=use_voice, bg=BG, fg=TEXT,
               selectcolor=PANEL, activebackground=BG,
               activeforeground=TEXT).pack(side="right", padx=8)

bottom = tk.Frame(root, bg=BG)
bottom.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
send_btn = tk.Button(bottom, text="Отправить")
send_btn.pack(side="right", padx=(8, 0))
entry = tk.Entry(bottom, font=FONT, bg=PANEL, fg=TEXT,
                 insertbackground=TEXT, relief="flat")
entry.pack(side="left", fill="x", expand=True, ipady=6)

chat = ScrolledText(root, wrap="word", font=FONT, bg=PANEL, fg=TEXT,
                    relief="flat", padx=10, pady=10, state="disabled")
chat.pack(fill="both", expand=True, padx=10, pady=10)
chat.tag_config("me", foreground=ME)
chat.tag_config("bot", foreground=BOT)
chat.tag_config("err", foreground="#ffb36b")


def show(who, text, tag):
    chat.config(state="normal")
    chat.insert("end", f"{who}: ", tag)
    chat.insert("end", text + "\n\n")
    chat.config(state="disabled")
    chat.see("end")


def worker(text, speak_it):
    try:
        reply = brain.ask(text, allow_actions=True)
        events.put(("reply", reply))
        if speak_it:
            events.put(("status", "Говорит…"))
            voice.speak(reply)
    except Exception as e:
        import traceback
        traceback.print_exc()
        events.put(("error", str(e)))
    events.put(("done", None))


def send(_event=None):
    global busy
    text = entry.get().strip()
    if busy or not text:
        return
    busy = True
    entry.delete(0, "end")
    show("Ты", text, "me")
    status.set("Думает…")
    send_btn.config(state="disabled")
    reset_btn.config(state="disabled")
    threading.Thread(target=worker, args=(text, use_voice.get()),
                     daemon=True).start()


def reset():
    brain.reset()
    chat.config(state="normal")
    chat.delete("1.0", "end")
    chat.config(state="disabled")


def poll():
    global busy
    while not events.empty():
        kind, data = events.get()
        if kind == "reply":
            show(config.NAME, data, "bot")
        elif kind == "status":
            status.set(data)
        elif kind == "error":
            show("Ошибка", data, "err")
        else:
            busy = False
            status.set("Напиши что-нибудь")
            send_btn.config(state="normal")
            reset_btn.config(state="normal")
    root.after(100, poll)

def preload():
    try:
        events.put(("status", "Загружаюсь…"))
        brain.warmup()
        voice.warmup()
    except Exception as e:
        events.put(("error", str(e)))
    events.put(("done", None))


busy = True
send_btn.config(state="disabled")
reset_btn.config(state="disabled")
threading.Thread(target=preload, daemon=True).start()

use_screen = tk.BooleanVar(value=False)
tk.Checkbutton(top, text="Экран", variable=use_screen, bg=BG, fg=TEXT,
               selectcolor=PANEL, activebackground=BG,
               activeforeground=TEXT).pack(side="right")
idle = 0


def screen_worker(speak_it):
    try:
        reply = brain.comment(screen.grab())
        events.put(("reply", reply))
        if speak_it:
            events.put(("status", "Говорит…"))
            voice.speak(reply)
    except Exception as e:
        events.put(("error", str(e)))
    events.put(("done", None))


def tick():
    global busy, idle
    idle = idle + 1 if use_screen.get() and not busy else 0
    if idle >= config.SCREEN_INTERVAL:
        idle = 0
        busy = True
        status.set("Смотрит на экран…")
        send_btn.config(state="disabled")
        reset_btn.config(state="disabled")
        threading.Thread(target=screen_worker, args=(use_voice.get(),),
                         daemon=True).start()
    root.after(1000, tick)


tick()

send_btn.config(command=send)
reset_btn.config(command=reset)
entry.bind("<Return>", send)
entry.focus()
poll()
root.mainloop()
