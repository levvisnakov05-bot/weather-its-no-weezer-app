import datetime
import time

import requests

from . import config
from .errors import ApiError, NetworkError
from .models import City, CurrentWeather, DailyForecast, WeatherReport


def _parse_report(payload: dict, city: City) -> WeatherReport:
    if not isinstance(payload, dict):
        raise ApiError("прогноз: ответ не является объектом JSON")

    current_raw = payload.get("current")
    daily_raw = payload.get("daily")
    if not isinstance(current_raw, dict) or not isinstance(daily_raw, dict):
        raise ApiError("прогноз: отсутствуют блоки current или daily")

    try:
        current = CurrentWeather(
            temperature=float(current_raw["temperature_2m"]),
            feels_like=float(current_raw["apparent_temperature"]),
            humidity=int(current_raw["relative_humidity_2m"]),
            wind_speed=float(current_raw["wind_speed_10m"]),
            code=int(current_raw["weather_code"]),
        )

        dates = daily_raw["time"]
        codes = daily_raw["weather_code"]
        t_max = daily_raw["temperature_2m_max"]
        t_min = daily_raw["temperature_2m_min"]
        precip = daily_raw.get("precipitation_probability_max") or []

        if not (len(dates) == len(codes) == len(t_max) == len(t_min)):
            raise ApiError("прогноз: массивы daily разной длины")

        daily: list[DailyForecast] = []
        for index, date_text in enumerate(dates):
            probability = None
            if index < len(precip) and precip[index] is not None:
                probability = int(precip[index])

            daily.append(
                DailyForecast(
                    date=datetime.date.fromisoformat(date_text),
                    code=int(codes[index]),
                    t_min=float(t_min[index]),
                    t_max=float(t_max[index]),
                    precip_probability=probability,
                )
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise ApiError(f"прогноз: неверная структура данных ({exc})") from exc

    return WeatherReport(city=city, current=current, daily=daily)


def _get_with_retries(
    session: requests.Session, params: dict
) -> requests.Response:
    last_error = "неизвестная ошибка"

    for attempt in range(config.RETRIES + 1):
        try:
            response = session.get(
                config.BASE_URL_FORECAST,
                params=params,
                timeout=config.REQUEST_TIMEOUT,
            )
        except requests.Timeout:
            last_error = "превышено время ожидания"
        except requests.RequestException as exc:
            last_error = f"ошибка сети ({exc})"
        else:
            if response.status_code >= 500:
                last_error = f"сервер вернул ошибку {response.status_code}"
            elif response.status_code >= 400:
                raise ApiError(
                    f"прогноз: запрос отклонён, код {response.status_code}"
                )
            else:
                return response

        if attempt < config.RETRIES:
            time.sleep(2**attempt)

    raise NetworkError(f"прогноз: {last_error} (попыток: {config.RETRIES + 1})")


def fetch_payload(
    city: City,
    days: int = 5,
    session: requests.Session | None = None,
) -> dict:
    own_session = session is None
    if session is None:
        session = requests.Session()
        session.headers.update({"User-Agent": config.USER_AGENT})

    params = {
        "latitude": city.latitude,
        "longitude": city.longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "weather_code,wind_speed_10m"
        ),
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max"
        ),
        "timezone": "auto",
        "forecast_days": days,
    }

    try:
        response = _get_with_retries(session, params)
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError("прогноз: ответ не является корректным JSON") from exc
        if not isinstance(payload, dict):
            raise ApiError("прогноз: ответ не является объектом JSON")
        return payload
    finally:
        if own_session:
            session.close()


def fetch_weather(
    city: City,
    days: int = 5,
    session: requests.Session | None = None,
) -> WeatherReport:
    payload = fetch_payload(city, days=days, session=session)
    return _parse_report(payload, city)
