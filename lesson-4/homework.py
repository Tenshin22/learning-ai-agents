# === 1. Импорты и настройки API ===
import json
import httpx2
import os
from datetime import datetime

API_URL = "https://api.neuraldeep.ru/v1/chat/completions"
HEADERS = {"Authorization": f"Bearer {os.environ['NEURALDEEP_API_TOKEN']}"}
SYSTEM_PROMPT = "Ты полезный ассистент. Отвечай коротко и по делу."

# === 2. Функции-инструменты ===
def get_weather():
    # Запрос к погодному API (как в твоём ex4.py)
    return "Красноярск: +7 °C, облачно"

def get_current_time():
    return datetime.now().strftime("%H:%M")

def calc(math_text):
    return str(eval(math_text))

# === 3. Словарь TOOLS ===
TOOLS = {
    "get_weather": get_weather,
    "get_current_time": get_current_time,
    "calc": calc,
}

# === 4. Схема TOOLS_SCHEMA ===
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "calc",
            "description": "Считать математические выражения на Python (поддерживает +, -, *, /, **, скобки)",
            "parameters": {
               "type": "object",
               "parameters": {
                   "massages": {
                       "type": "string",
                       "description": "Математическое выражение для вычисления, например: '(125 * 48) / 2'"
                   }
               }   
            }
        } 
    }
]

# === 5. Запрос ask_neuraldeep() ===
def ask_neuraldeep(messages, tools=None):
    payload = {
        "model": "qwen3.6-35b-a3b",
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools
    
    resp = httpx2.post(
    API_URL,
    headers=HEADERS,
    json=payload,
    timeout=60,  # ждём до 60 секунд
    )
    
    return resp.json()["choices"][0]["message"]

# === 6. Цикл run_agent() и чат ===
def run_agent(messages, tools=TOOLS_SCHEMA):
    for step in range(3):
        msg = ask_neuraldeep(messages, tools=TOOLS_SCHEMA)
        if not msg.get("tool_calls"):
            return msg["content"]

        messages.append(msg)
        for call in msg["tool_calls"]:
            name = call["function"]["name"]
            args = json.loads(call["function"].get("arguments", "{}"))
            func = TOOLS.get(name)
            if func is None:
                result = "Функция запрещена"
            else:
                result = func(**args)
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": str(result),
            })
    return "Остановился: слишком много шагов."

history = []
while True:
    user_prompt = input("Ваш вопрос: ")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history.copy()
    messages.append({"role": "user", "content": user_prompt})

    answer = run_agent(messages, tools=TOOLS_SCHEMA)
    print(answer)

    history.append({"role": "user", "content": user_prompt})
    history.append({"role": "assistant", "content": answer})