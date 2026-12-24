# Настройка календаря `khal` в WSL Ubuntu (Красноярск)

Инструмент `lesson-5/calendar_tool.py` хранит занятия в обычных `.ics`-файлах, а список предстоящих занятий показывает через консольный календарь `khal` с учётом часового пояса Красноярска (`Asia/Krasnoyarsk`, UTC+7).

## 1. Выставь часовой пояс Красноярска в WSL Ubuntu

Проверь текущее время и пояс:

```bash
date
```

Если пояс не Красноярск (`+07` / `KRAT`), установи его:

```bash
sudo timedatectl set-timezone Asia/Krasnoyarsk
```

> Если в твоём WSL `systemd` выключен и `timedatectl` выдаёт ошибку, добавь в `~/.bashrc`:
> ```bash
> export TZ=Asia/Krasnoyarsk
> ```
> и примени изменения: `source ~/.bashrc`.

## 2. Установи `khal`

```bash
sudo apt update && sudo apt install -y khal
```

## 3. Создай папку календаря и конфиг

```bash
mkdir -p ~/.local/share/khal/calendars/lessons
mkdir -p ~/.config/khal
cat <<'EOF' > ~/.config/khal/config
[calendars]
[[lessons]]
path = ~/.local/share/khal/calendars/lessons
type = calendar

[locale]
timeformat = %H:%M
dateformat = %Y-%m-%d
longdateformat = %Y-%m-%d
datetimeformat = %Y-%m-%d %H:%M
longdatetimeformat = %Y-%m-%d %H:%M
local_timezone = Asia/Krasnoyarsk
default_timezone = Asia/Krasnoyarsk
EOF
```

## 4. Проверь, что календарь работает

```bash
khal calendar
khal list today 365d
```

Если ошибок нет — всё готово.

## 5. Запусти агента и попробуй команды

Запуск из корня репозитория (убедись, что в `.env` задан `NEURALDEEP_API_TOKEN`):

```bash
uv run lesson-5/main.py
```

или через `just`:

```bash
just lesson5
```

### Примеры сообщений агенту

1. **Добавить дни из Telegram (время по МСК):**
   > Алексей вот дни на ноябрь 2026: 6, 7, 13, 14, 27, 28. Занимаемся в 15:00 по МСК.

2. **Перенести занятие (время по Красноярску):**
   > Перенеси занятие с 2026-11-06 на 2026-11-08 в 20:00 по Красноярску.

3. **Посмотреть расписание:**
   > Какие занятия у меня запланированы?
