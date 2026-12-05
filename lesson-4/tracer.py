import functools
import json
import time
from datetime import datetime


class Tracer:
    def __init__(self, filename="trace.json"):
        self.filename = filename
        self.traces = []
        self.step = 0

    def wrap(self, client):
        """Оборачивает client.chat.completions.create для автоматической записи."""
        original_create = client.chat.completions.create

        @functools.wraps(original_create)
        def traced_create(*args, **kwargs):
            self.step += 1
            t0 = time.perf_counter()
            messages = kwargs.get("messages", [])
            messages_snapshot = [m.copy() for m in messages]

            response = original_create(*args, **kwargs)

            duration = round(time.perf_counter() - t0, 3)
            msg = response.choices[0].message

            self.traces.append(
                {
                    "step": self.step,
                    "timestamp": datetime.now().isoformat(),
                    "duration_sec": duration,
                    "request_messages": messages_snapshot,
                    "model_output": {
                        "content": msg.content,
                        "reasoning_content": getattr(msg, "reasoning_content", None),
                        "finish_reason": response.choices[0].finish_reason,
                        "usage": response.usage.model_dump() if response.usage else None,
                    },
                    "tools_called": [],
                    "error": None,
                    "raw_response": response.model_dump(),
                }
            )
            return response

        client.chat.completions.create = traced_create
        return client

    def tool(self, func):
        """Декоратор для записи вызовов инструментов, их аргументов и ошибок."""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            record = {
                "name": func.__name__,
                "args": [repr(a) for a in args],
                "kwargs": {k: repr(v) for k, v in kwargs.items()},
                "result": None,
                "error": None,
            }
            if self.traces:
                self.traces[-1]["tools_called"].append(record)

            try:
                result = func(*args, **kwargs)
                record["result"] = result
                return result
            except Exception as e:
                record["error"] = f"{type(e).__name__}: {e}"
                raise

        return wrapper

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is KeyboardInterrupt and self.traces:
            self.traces[-1]["error"] = "Остановлено вручную (Ctrl+C)"
        elif exc_type is not None and self.traces:
            self.traces[-1]["error"] = f"{exc_type.__name__}: {exc_val}"

        with open(self.filename, "w", encoding="utf-8") as f:
            json.dump(self.traces, f, ensure_ascii=False, indent=2)

        print(f"\n[Tracer] Сохранено шагов: {len(self.traces)} -> {self.filename}")
        return False  # не прячем ошибку в консоли, если скрипт упал
