import os
from datetime import datetime
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from tracer import Tracer
import netcheck
import re
from settings import load_settings

settings = load_settings()
tracer = Tracer()

client = tracer.wrap(
    netcheck.wrap(
        OpenAI(
            api_key=os.environ["NEURALDEEP_API_TOKEN"],
            base_url="https://api.neuraldeep.ru/v1",
        )
    )
)


# --- ШАГ 1. Создаём две обычные функции (наши инструменты) ---


@tracer.tool
def get_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@tracer.tool
def calc(math_text):
    if not math_text:
        return "Ошибка: не найдено выражение после CALC"
    try:
        return str(eval(math_text))
    except Exception as e:
        return f"Ошибка вычисления: {e}"



# унификация операторов до фильтрации (× ÷ − ^ eval не ест, ^ это ещё и XOR!)
_TRANSLATE = str.maketrans({"×": "*", "÷": "/", "−": "-", "–": "-", "^": "**"})

# непрерывный кусок допустимых символов: цифры, скобки, арифметика, пробелы
_EXPR = re.compile(r"\s*([\d(+\-][\d+\-*/().%\s]*)")


def extract_calc_expr(text: str) -> str | None:
    """Находит CALC, отрезает всё до него и его, возвращает выражение для eval."""
    m = re.search(r"CALC", text, re.IGNORECASE)
    if not m:
        return ""
    tail = text[m.end():].translate(_TRANSLATE)
    m2 = _EXPR.match(tail)          # берём до первой чужой буквы/мусора
    if not m2:
        return ""
    return m2.group(1).strip()

# --- ШАГ 2. Пишем инструкцию для нейросети ---

prompt = """
У тебя есть 2 команды:
1) Чтобы узнать время, напиши только слово: TIME
2) Чтобы посчитать, напиши CALC и через пробел пример (например: CALC 2 + 2)

Если команды не нужны, просто отвечай пользователю обычным текстом.
"""

messages: list[ChatCompletionMessageParam] = [
    {"role": "system", "content": prompt},
    {"role": "user", "content": "Который час и сколько будет 15 * 4?"},
]

max_steps = settings["max_steps"]
carent_steps = 0
# --- ШАГ 3. Запускаем цикл общения ---

with tracer:
    while carent_steps <= max_steps:
        carent_steps += 1
        response = client.chat.completions.create(
            model=settings["model"],
            messages=messages,
            temperature=settings["temperature"],
            max_tokens=settings["max_tokens"],
        )

        reply = response.choices[0].message.content or ""
        print("ИИ ответил:", reply)

        if "TIME" in reply and "CALC" in reply:
            result_1 = get_time()
            math_text = extract_calc_expr(reply)
            result_2 = calc(math_text)
            
            result = f"{result_1}\n + {result_2}"

        elif "TIME" in reply:
            result = get_time()

        elif "CALC " in reply:
            math_text = extract_calc_expr(reply)
            result = calc(math_text)

        else:
            break

        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "user", "content": "Результат: " + result})
