"""Минималистичный агент учёта занятий с самописным тул-колингом и трейсами."""

import os

from openai import OpenAI, OpenAIError

import calendar_tool
from settings import load_settings
from tracer import Tracer

settings = load_settings()
tracer = Tracer()
client = tracer.wrap(
    OpenAI(
        api_key=os.environ["NEURALDEEP_API_TOKEN"],
        base_url="https://api.neuraldeep.ru/v1",
    )
)

# Подключаем инструменты календаря к трейсеру
get_now = tracer.tool(calendar_tool.get_now)
list_lessons = tracer.tool(calendar_tool.list_lessons)
add_lesson = tracer.tool(calendar_tool.add_lesson)
move_lesson = tracer.tool(calendar_tool.move_lesson)
delete_lesson = tracer.tool(calendar_tool.delete_lesson)

messages = [{"role": "system", "content": settings["system_prompt"]}]

print("Агент учёта занятий запущен (Красноярск / Москва).")
print("Команды чата: /clear — очистить историю, /exit или выход — завершить.\n")

try:
    with tracer:
        while True:
            user_input = input("Ты: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("/exit", "выход"):
                break
            if user_input.lower() == "/clear":
                messages = messages[:1]
                print("История очищена.\n")
                continue

            messages.append({"role": "user", "content": user_input})

            step = 0
            while step < settings["max_steps"]:
                step += 1
                try:
                    response = client.chat.completions.create(
                        model=settings["model"],
                        messages=messages,
                        temperature=settings["temperature"],
                        max_tokens=settings["max_tokens"],
                    )
                except OpenAIError as err:
                    print(f"Ошибка API: {err}\n")
                    break

                reply = (response.choices[0].message.content or "").strip()
                first_line = reply.splitlines()[0].strip() if reply else ""
                parts = first_line.split()
                cmd = parts[0] if parts else ""

                if cmd == "NOW":
                    result = get_now()
                elif cmd == "LIST":
                    result = list_lessons()
                elif cmd == "ADD":
                    if len(parts) < 3:
                        result = "Ошибка: формат ADD YYYY-MM-DD HH:MM KRAS|MSK"
                    else:
                        tz = parts[3] if len(parts) >= 4 else "KRAS"
                        result = add_lesson(parts[1], parts[2], tz)
                elif cmd == "MOVE":
                    if len(parts) < 4:
                        result = "Ошибка: формат MOVE OLD_DATE NEW_DATE HH:MM KRAS|MSK"
                    else:
                        tz = parts[4] if len(parts) >= 5 else "KRAS"
                        result = move_lesson(parts[1], parts[2], parts[3], tz)
                elif cmd == "DELETE":
                    if len(parts) < 2:
                        result = "Ошибка: формат DELETE YYYY-MM-DD"
                    else:
                        result = delete_lesson(parts[1])
                else:
                    print(f"Агент: {reply}\n")
                    messages.append({"role": "assistant", "content": reply})
                    break

                print(f"[инструмент] {first_line} -> {result}")
                messages.append({"role": "assistant", "content": reply})
                messages.append({"role": "user", "content": "Результат: " + result})
            else:
                print("Остановился: достигнут лимит шагов.\n")
finally:
    client.close()
