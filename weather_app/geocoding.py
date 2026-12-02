import requests

from . import config
from .errors import ApiError, CityNotFoundError, NetworkError
from .models import City


def _parse_cities(payload: dict) -> list[City]:
    if not isinstance(payload, dict):
        raise ApiError("геокодинг вернул не объект JSON")

    results = payload.get("results") or []
    if not isinstance(results, list):
        raise ApiError("поле results в ответе геокодинга не является списком")

    cities: list[City] = []
    for item in results:
        try:
            cities.append(
                City(
                    name=item["name"],
                    country=item.get("country"),
                    admin1=item.get("admin1"),
                    latitude=float(item["latitude"]),
                    longitude=float(item["longitude"]),
                    timezone=item.get("timezone"),
                )
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ApiError("неверная структура элемента в results") from exc

    return cities


def search_cities(name: str, limit: int = 5) -> list[City]:
    params = {
        "name": name,
        "count": limit,
        "language": "ru",
        "format": "json",
    }

    try:
        response = requests.get(
            config.BASE_URL_GEOCODING,
            params=params,
            timeout=config.REQUEST_TIMEOUT,
            headers={"User-Agent": config.USER_AGENT},
        )
    except requests.Timeout as exc:
        raise NetworkError("геокодинг: превышено время ожидания") from exc
    except requests.RequestException as exc:
        raise NetworkError(f"геокодинг: ошибка сети ({exc})") from exc

    if response.status_code >= 500:
        raise NetworkError(
            f"геокодинг: сервер вернул ошибку {response.status_code}"
        )
    if response.status_code >= 400:
        raise ApiError(
            f"геокодинг: запрос отклонён, код {response.status_code}"
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise ApiError("геокодинг: ответ не является корректным JSON") from exc

    return _parse_cities(payload)


def resolve_city(name: str) -> City:
    cities = search_cities(name)
    if not cities:
        raise CityNotFoundError(f"город не найден: {name}")
    return cities[0]
