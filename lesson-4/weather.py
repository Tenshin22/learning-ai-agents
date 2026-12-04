import httpx2
from datetime import datetime, timedelta, timezone


def get_weather():
    now = datetime.now(timezone(timedelta(hours=7)))

    # 1. Получаем температуру со станции Красноярска
    params = {
        "time_begin": (now - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S"),
        "time_end": now.strftime("%Y-%m-%d %H:%M:%S"),
        "time_interval": "hour",
        "sites": 4228,
    }

    response = httpx2.get(
        "https://air.krasn.ru/api/2.0/data",
        params=params,
        timeout=10,
    )
    response.raise_for_status()

    krasn_temp = float(response.json()["data"][-1]["t"])

    # 2. Получаем температуру из Open-Meteo
    params = {
        "latitude": 56.0184,
        "longitude": 92.8672,
        "current": "temperature_2m",
    }

    response = httpx2.get(
        "https://api.open-meteo.com/v1/forecast",
        params=params,
        timeout=10,
    )
    response.raise_for_status()

    meteo_temp = float(response.json()["current"]["temperature_2m"])

    # 3. Вычисляем среднюю температуру
    temperature = (krasn_temp + meteo_temp) / 2
    
    return round(temperature, 1)
