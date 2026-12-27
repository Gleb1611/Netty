import ollama

import actions
import config
import emotions

history = []
PARAMS = dict(model=config.MODEL, think=False, keep_alive="30m",
              options={"num_ctx": config.NUM_CTX})


def is_safe(text):
    low = text.lower()
    return not any(word in low for word in config.BANNED)


def _messages(user, change=True):
    system = config.SYSTEM + emotions.update(user["content"], change)
    return ([{"role": "system", "content": system}]
            + history[-config.HISTORY:] + [user])


def _remember(user_text, reply):
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": reply})


def ask(text, image=None, allow_actions=False):
    if not is_safe(text):
        return "Такое я обсуждать не буду."

    done_now = actions.command(text) if allow_actions else None
    if done_now:
        note = (f"(Команда уже выполнена программой. Итог: {done_now}. "
                "Скажи об этом одной фразой в своём характере.)")
        response = ollama.chat(
            messages=_messages({"role": "user", "content": note}, change=False),
            **PARAMS)
        reply = (response.message.content or "").strip() or done_now
        if not is_safe(reply):
            reply = done_now
        _remember(text, reply)
        return reply
    
    user = {"role": "user", "content": text}
    if image:
        user["images"] = [image]
    messages = _messages(user)
    response = ollama.chat(messages=messages,
                           tools=actions.TOOLS if allow_actions else None,
                           **PARAMS)
    done = []
    if response.message.tool_calls:
        messages.append(response.message)
        for call in response.message.tool_calls:
            result = actions.run(call.function.name, call.function.arguments)
            done.append(result)
            messages.append({"role": "tool", "content": result,
                             "tool_name": call.function.name})
        response = ollama.chat(messages=messages, **PARAMS)
    reply = (response.message.content or "").strip() or ". ".join(done)
    if not is_safe(reply):
        reply = "Ой, это я лучше не скажу."
    _remember(text, reply)
    return reply


def comment(image):
    prompt = ("Это экран собеседника прямо сейчас. Выбери одну конкретную деталь "
              "и прямо выскажи о ней своё мнение или подколи. Не уходи от темы "
              "и не говори, что тебе лень смотреть. Не зачитывай пароли, "
              "переписку и личные данные.")
    user = {"role": "user", "content": prompt, "images": [image]}
    response = ollama.chat(messages=_messages(user, change=False), **PARAMS)
    reply = (response.message.content or "").strip()
    if not is_safe(reply):
        reply = "Так, это я комментировать не буду."
    _remember("(ты посмотрела на экран)", reply)
    return reply


def warmup():
    ollama.generate(model=config.MODEL, keep_alive="30m",
                    options={"num_ctx": config.NUM_CTX})


def reset():
    history.clear()
    emotions.reset()