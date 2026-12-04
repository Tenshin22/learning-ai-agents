from datetime import datetime
from openai import OpenAI
import os

os.environ["OPENAI_LOG"] = "debug" 

# Подключаемся к DeepSeek (указываем свой API-ключ и адрес сервера)
client = OpenAI(api_key=os.environ["NEURALDEEP_API_TOKEN"], base_url="https://api.neuraldeep.ru/v1")


# --- ШАГ 1. Создаём две обычные функции (наши инструменты) ---


def get_time():
    # Узнаём текущее время на компьютере и превращаем его в обычный текст
    return str(datetime.now())


def calc(math_text):
    # eval() берёт строку вроде "15 * 4" и считает её как калькулятор
    return str(eval(math_text))


# --- ШАГ 2. Пишем инструкцию для нейросети ---

# Объясняем модели, какие кодовые слова она может использовать вместо обычного ответа
prompt = """
У тебя есть 2 команды:
1) Чтобы узнать время, напиши только слово: TIME
2) Чтобы посчитать, напиши CALC и через пробел пример (например: CALC 2 + 2)

Если команды не нужны, просто отвечай пользователю обычным текстом.
"""

# Список messages — это вся история переписки, которую мы отправляем нейросети
messages = [
    {"role": "system", "content": prompt},  # системная инструкция для ИИ
    {"role": "user", "content": "Который час и сколько будет 15 * 4?"},  # вопрос человека
]


# --- ШАГ 3. Запускаем цикл общения ---

while True:
    # Отправляем историю переписки в DeepSeek и ждём ответ
    response = client.chat.completions.create(
        model="qwen3.6-35b-a3b",
        messages=messages,
    )

    # Достаём текст ответа нейросети из объекта response
    reply = response.choices[0].message.content
    print("ИИ ответил:", reply)

    # Проверяем, не попросила ли нейросеть запустить какой-нибудь инструмент
    if "TIME" in reply:
        # Модель написала TIME -> запускаем нашу функцию времени
        result = get_time()

    elif "CALC " in reply:
        # Стираем "CALC " из ответа, чтобы остался только сам пример (например, "15 * 4")
        math_text = reply.replace("CALC ", "")
        # Передаём этот пример в нашу функцию-калькулятор
        result = calc(math_text)

    else:
        # Кодовых слов нет — значит, ИИ собрал все данные и дал финальный ответ человеку.
        # Выходим из цикла!
        break

    # Запоминаем в истории диалога команду, которую прислал ИИ
    messages.append({"role": "assistant", "content": reply})

    # Подкладываем результат работы нашей функции обратно в чат под видом сообщения,
    # чтобы ИИ увидел цифры и продолжил решать задачу
    messages.append({"role": "user", "content": "Результат: " + result})
