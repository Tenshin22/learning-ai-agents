"""Инструменты календаря (khal) для учёта занятий в Красноярске и Москве."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess

CALENDAR_DIR = Path.home() / ".local/share/khal/calendars/lessons"
KRAS_TZ = timezone(timedelta(hours=7))
MSK_TZ = timezone(timedelta(hours=3))


def _parse_dt(date_str: str, time_str: str, tz: str) -> tuple[datetime, datetime]:
    """Разбирает дату и время и возвращает пару (время_Красноярск, время_Москва)."""
    source_tz = MSK_TZ if tz.upper() == "MSK" else KRAS_TZ
    dt = datetime.fromisoformat(f"{date_str}T{time_str}").replace(tzinfo=source_tz)
    return dt.astimezone(KRAS_TZ), dt.astimezone(MSK_TZ)


def get_now() -> str:
    """Возвращает текущую дату и время в Красноярске и Москве."""
    now_utc = datetime.now(timezone.utc)
    now_kras = now_utc.astimezone(KRAS_TZ)
    now_msk = now_utc.astimezone(MSK_TZ)
    return (
        f"Сейчас: {now_kras.strftime('%Y-%m-%d, %H:%M')} Красноярск "
        f"({now_msk.strftime('%H:%M')} МСК)"
    )


def add_lesson(date_str: str, time_str: str, tz: str = "KRAS") -> str:
    """Добавляет часовое занятие в календарь khal (в виде .ics файла)."""
    try:
        dt_kras, dt_msk = _parse_dt(date_str, time_str, tz)
    except ValueError:
        return (
            f"Ошибка формата даты или времени: {date_str} {time_str}. "
            "Ожидается YYYY-MM-DD HH:MM."
        )

    dt_start_utc = dt_kras.astimezone(timezone.utc)
    dt_end_utc = dt_start_utc + timedelta(hours=1)
    stamp_utc = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    kras_date = dt_kras.strftime("%Y-%m-%d")
    kras_hm = dt_kras.strftime("%H:%M")
    msk_hm = dt_msk.strftime("%H:%M")

    ics_text = (
        "BEGIN:VCALENDAR\n"
        "VERSION:2.0\n"
        "PRODID:-//lesson-5//lessons//RU\n"
        "BEGIN:VEVENT\n"
        f"UID:lesson-{kras_date}@learning-ai-agents\n"
        f"DTSTAMP:{stamp_utc}\n"
        f"DTSTART:{dt_start_utc.strftime('%Y%m%dT%H%M%SZ')}\n"
        f"DTEND:{dt_end_utc.strftime('%Y%m%dT%H%M%SZ')}\n"
        f"SUMMARY:Занятие с Алексеем ({kras_hm} КРС / {msk_hm} МСК)\n"
        "END:VEVENT\n"
        "END:VCALENDAR\n"
    )

    CALENDAR_DIR.mkdir(parents=True, exist_ok=True)
    file_path = CALENDAR_DIR / f"lesson_{kras_date}.ics"
    file_path.write_text(ics_text, encoding="utf-8")

    return f"Добавлено занятие: {kras_date}, {kras_hm} Красноярск ({msk_hm} МСК)"


def delete_lesson(date_str: str) -> str:
    """Удаляет занятие на указанную дату (YYYY-MM-DD)."""
    file_path = CALENDAR_DIR / f"lesson_{date_str}.ics"
    if not file_path.exists():
        return f"Занятие на {date_str} не найдено."
    file_path.unlink()
    return f"Занятие на {date_str} удалено."


def move_lesson(old_date: str, new_date: str, new_time: str, tz: str = "KRAS") -> str:
    """Переносит занятие со старой даты на новую дату и время."""
    old_file = CALENDAR_DIR / f"lesson_{old_date}.ics"
    existed = old_file.exists()
    if existed:
        old_file.unlink()

    added_msg = add_lesson(new_date, new_time, tz)
    if existed:
        return f"Старое занятие на {old_date} удалено. {added_msg}"
    return f"Старое занятие на {old_date} не найдено. {added_msg}"


def list_lessons() -> str:
    """Показывает предстоящие занятия с помощью консольного календаря khal."""
    try:
        proc = subprocess.run(
            ["khal", "list", "today", "365d"],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return (
            "Программа khal не найдена. "
            "Установи и настрой её по инструкции lesson-5/SETUP_CALENDAR.md"
        )

    if proc.returncode != 0:
        err = proc.stderr.strip() or "неизвестная ошибка khal"
        return f"Ошибка khal: {err}"

    return proc.stdout.strip() or "Предстоящих занятий пока нет."
