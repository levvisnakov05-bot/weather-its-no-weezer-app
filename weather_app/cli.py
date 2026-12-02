import argparse
import dataclasses
import json
import sys

from . import cache, config, geocoding, weather_api
from .errors import CityNotFoundError
from .formatter import format_report
from .models import WeatherReport


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: ошибка: {message}\n")


def _days(value: str) -> int:
    try:
        days = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"ожидается целое число, получено: {value!r}"
        ) from None

    if not 1 <= days <= config.MAX_FORECAST_DAYS:
        raise argparse.ArgumentTypeError(
            f"допустимо от 1 до {config.MAX_FORECAST_DAYS}, получено {days}"
        )
    return days


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        prog="weather",
        description="Прогноз погоды из Open-Meteo (без API-ключа).",
    )
    parser.add_argument(
        "city",
        nargs="?",
        default=config.DEFAULT_CITY,
        help=f"название города (по умолчанию: {config.DEFAULT_CITY})",
    )
    parser.add_argument(
        "--days",
        type=_days,
        default=config.DEFAULT_FORECAST_DAYS,
        help=(
            "число дней прогноза, "
            f"1..{config.MAX_FORECAST_DAYS} (по умолчанию: {config.DEFAULT_FORECAST_DAYS})"
        ),
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="не читать и не писать кэш",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="вывести отчёт в формате JSON",
    )
    parser.add_argument(
        "--search",
        action="store_true",
        help="показать список найденных городов",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def _format_search(cities: list) -> str:
    if not cities:
        return "Города не найдены."

    lines = []
    for index, city in enumerate(cities, start=1):
        parts = [city.name]
        if city.admin1 and city.admin1 != city.name:
            parts.append(city.admin1)
        location = ", ".join(parts)
        if city.country:
            location = f"{location} ({city.country})"
        lines.append(
            f"{index}. {location} — {city.latitude:.2f}, {city.longitude:.2f}"
        )
    return "\n".join(lines)


def _report_to_json(report) -> str:
    data = dataclasses.asdict(report)
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def load_report(
    city_name: str,
    days: int,
    use_cache: bool = True,
) -> WeatherReport:
    city = geocoding.resolve_city(city_name)
    key = cache.make_key(city.latitude, city.longitude, days)

    payload = None
    if use_cache:
        payload = cache.get(key)
    from_cache = payload is not None

    if payload is None:
        payload = weather_api.fetch_payload(city, days=days)
        if use_cache:
            cache.put(key, payload)

    return dataclasses.replace(
        weather_api._parse_report(payload, city),
        from_cache=from_cache,
    )


def run(args: argparse.Namespace) -> str:
    if args.search:
        cities = geocoding.search_cities(args.city)
        if not cities:
            raise CityNotFoundError(f"город не найден: {args.city}")
        return _format_search(cities)

    report = load_report(args.city, args.days, use_cache=not args.no_cache)

    if args.json:
        return _report_to_json(report)
    return format_report(report)
