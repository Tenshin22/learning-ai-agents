import os

from openai import OpenAI, OpenAIError


# Настройки нейросети
MODEL = "qwen3.6-35b-a3b"
SYSTEM_PROMPT = "Ты помощник."

# Создаём клиент для общения с NeuralDeep.
# API-ключ загружается из .env через uv при запуске программы.
client = OpenAI(
    api_key=os.environ["NEURALDEEP_API_TOKEN"],
    base_url="https://api.neuraldeep.ru/v1",
)

# История нашего диалога.
# Это обычный список словарей, который хранится в оперативной памяти.
# Первое сообщение задаёт поведение нейросети.
messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT,
    }
]


# Основной цикл чата.
# while True позволяет общаться сколько угодно раз.
# Завершаем цикл командой /exit.
while True:
    user_prompt = input("\nВы: ").strip()

    # Если пользователь ничего не написал — спрашиваем снова.
    if not user_prompt:
        continue

    # Команда завершения диалога.
    if user_prompt.lower() in ("/exit", "выход"):
        print("Чат завершён.")
        break

    # Команда очистки истории.
    # Сохраняем только первое системное сообщение.
    if user_prompt == "/clear":
        messages = messages[:1]
        print("История очищена.")
        continue

    # Добавляем новое сообщение пользователя в историю.
    messages.append({
        "role": "user",
        "content": user_prompt,
    })

    try:
        # Отправляем ВСЮ историю сообщений нейросети.
        # Благодаря этому она видит предыдущие вопросы и ответы.
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=1.0,
            max_tokens=2000,
        )

        # Получаем текст ответа нейросети.
        answer = response.choices[0].message.content or ""

    except OpenAIError as error:
        print(f"Ошибка API: {error}")

        # Если запрос не удался, удаляем последнее сообщение.
        # Иначе оно останется в истории без ответа нейросети.
        messages.pop()
        continue

    # Показываем ответ пользователю.
    print(f"\nНейросеть: {answer}")

    # Сохраняем ответ нейросети в историю.
    # Теперь при следующем запросе она увидит и этот ответ.
    messages.append({
        "role": "assistant",
        "content": answer,
    })

# Закрываем HTTP-соединения после завершения чата.
client.close()
