import datetime
from dataclasses import dataclass, field


@dataclass(frozen=True)
class City:
    name: str
    country: str | None
    admin1: str | None
    latitude: float
    longitude: float
    timezone: str | None


@dataclass(frozen=True)
class CurrentWeather:
    temperature: float
    feels_like: float
    humidity: int
    wind_speed: float
    code: int


@dataclass(frozen=True)
class DailyForecast:
    date: datetime.date
    code: int
    t_min: float
    t_max: float
    precip_probability: int | None


@dataclass(frozen=True)
class WeatherReport:
    city: City
    current: CurrentWeather
    daily: list[DailyForecast] = field(default_factory=list)
    fetched_at: datetime.datetime = field(
        default_factory=lambda: datetime.datetime.now()
    )
    from_cache: bool = False
