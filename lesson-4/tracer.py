import functools
import json
import secrets
import time
from datetime import datetime
from pathlib import Path


# Папка для трассировок рядом с этим файлом (lesson-4/traces),
# чтобы путь не зависел от текущей директории запуска.
DEFAULT_TRACE_DIR = Path(__file__).resolve().parent / "traces"


class Tracer:
    def __init__(self, trace_dir=DEFAULT_TRACE_DIR):
        self.trace_dir = Path(trace_dir)
        self.traces = []
        self.step = 0

        # У каждой сессии свой файл, чтобы новые запуски не перезаписывали старые.
        # Короткий случайный суффикс защищает от совпадений в пределах одной секунды.
        now = datetime.now()
        self.started_at = now.isoformat()
        timestamp = now.strftime("%Y%m%d_%H%M%S")

        # Подбираем id, пока не найдём свободное имя файла:
        # так даже случайное совпадение не перезапишет чужую трассу.
        while True:
            self.session_id = f"{timestamp}_{secrets.token_hex(3)}"
            self.session_file = self.trace_dir / f"trace_{self.session_id}.json"
            if not self.session_file.exists():
                break

        self.session_error = None

    def save(self):
        """Сохраняет текущую сессию в отдельный JSON-файл."""
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        session = {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "ended_at": datetime.now().isoformat(),
            "error": self.session_error,
            "traces": self.traces,
        }
        with open(self.session_file, "w", encoding="utf-8") as f:
            json.dump(session, f, ensure_ascii=False, indent=2)
        return self.session_file

    def wrap(self, client):
        """Оборачивает client.chat.completions.create для автоматической записи."""
        original_create = client.chat.completions.create

        @functools.wraps(original_create)
        def traced_create(*args, **kwargs):
            self.step += 1
            t0 = time.perf_counter()
            messages = kwargs.get("messages", [])
            messages_snapshot = [m.copy() for m in messages]

            trace = {
                "step": self.step,
                "timestamp": datetime.now().isoformat(),
                "duration_sec": None,
                "request_messages": messages_snapshot,
                "model_output": None,
                "tools_called": [],
                "error": None,
                "raw_response": None,
            }
            self.traces.append(trace)

            try:
                response = original_create(*args, **kwargs)
            except Exception as e:
                trace["duration_sec"] = round(time.perf_counter() - t0, 3)
                trace["error"] = f"{type(e).__name__}: {e}"
                self.save()
                raise

            duration = round(time.perf_counter() - t0, 3)
            msg = response.choices[0].message
            trace["duration_sec"] = duration
            trace["model_output"] = {
                "content": msg.content,
                "reasoning_content": getattr(msg, "reasoning_content", None),
                "finish_reason": response.choices[0].finish_reason,
                "usage": response.usage.model_dump() if response.usage else None,
            }
            trace["raw_response"] = response.model_dump()
            self.save()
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
        if exc_type is KeyboardInterrupt:
            self.session_error = "Остановлено вручную (Ctrl+C)"
        elif exc_type is not None:
            self.session_error = f"{exc_type.__name__}: {exc_val}"

        path = self.save()
        print(f"\n[Tracer] Сессия {self.session_id}: сохранено шагов: {len(self.traces)} -> {path}")
        return False  # не прячем ошибку в консоли, если скрипт упал
