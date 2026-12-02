from .models import WeatherReport
from .weather_codes import describe

WEEKDAYS = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

DAILY_COLUMNS = (
    ("Дата", False),
    ("День", False),
    ("Условия", False),
    ("Мин, °C", True),
    ("Макс, °C", True),
    ("Осадки, %", True),
)


def _format_temperature(value: float) -> str:
    return f"{value:.1f}"


def _format_probability(value: int | None) -> str:
    if value is None:
        return "—"
    return str(value)


def format_current(report: WeatherReport) -> str:
    city = report.city
    location = city.name
    if city.admin1 and city.admin1 != city.name:
        location = f"{location}, {city.admin1}"
    if city.country:
        location = f"{location} ({city.country})"

    updated = report.fetched_at.strftime("%d.%m.%Y %H:%M")
    cache_mark = " (из кэша)" if report.from_cache else ""

    current = report.current
    lines = [
        f"Погода: {location}",
        f"Обновлено: {updated}{cache_mark}",
        "",
        f"Сейчас: {_format_temperature(current.temperature)} °C"
        f" (ощущается как {_format_temperature(current.feels_like)} °C)",
        f"Условия: {describe(current.code)}",
        f"Влажность: {current.humidity} %, "
        f"ветер: {_format_temperature(current.wind_speed)} км/ч",
    ]
    return "\n".join(lines)


def format_daily(report: WeatherReport) -> str:
    if not report.daily:
        return "Прогноз недоступен."

    rows: list[tuple[str, ...]] = []
    for day in report.daily:
        rows.append(
            (
                day.date.strftime("%d.%m.%Y"),
                WEEKDAYS[day.date.weekday()],
                describe(day.code),
                _format_temperature(day.t_min),
                _format_temperature(day.t_max),
                _format_probability(day.precip_probability),
            )
        )

    headers = tuple(title for title, _ in DAILY_COLUMNS)
    align_right = tuple(right for _, right in DAILY_COLUMNS)

    widths = []
    for index, header in enumerate(headers):
        column_values = [row[index] for row in rows]
        widths.append(max(len(header), *(len(value) for value in column_values)))

    def render_row(values: tuple[str, ...]) -> str:
        cells = []
        for index, value in enumerate(values):
            if align_right[index]:
                cells.append(value.rjust(widths[index]))
            else:
                cells.append(value.ljust(widths[index]))
        return "  ".join(cells)

    separator = "  ".join("-" * width for width in widths)

    lines = [render_row(headers), separator]
    lines.extend(render_row(row) for row in rows)
    return "\n".join(lines)


def format_report(report: WeatherReport) -> str:
    return f"{format_current(report)}\n\n{format_daily(report)}"
