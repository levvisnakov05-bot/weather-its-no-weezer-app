import os
import tempfile

BASE_URL_GEOCODING = os.environ.get(
    "WEATHER_GEOCODING_URL",
    "https://geocoding-api.open-meteo.com/v1/search",
)
BASE_URL_FORECAST = os.environ.get(
    "WEATHER_FORECAST_URL",
    "https://api.open-meteo.com/v1/forecast",
)

REQUEST_TIMEOUT = int(os.environ.get("WEATHER_TIMEOUT", "10"))
RETRIES = int(os.environ.get("WEATHER_RETRIES", "2"))

CACHE_TTL_SECONDS = int(os.environ.get("WEATHER_CACHE_TTL", "600"))
CACHE_DIR = os.environ.get(
    "WEATHER_CACHE_DIR",
    os.path.join(tempfile.gettempdir(), "weather_app"),
)

DEFAULT_CITY = os.environ.get("WEATHER_DEFAULT_CITY", "Хабаровск")
MAX_FORECAST_DAYS = int(os.environ.get("WEATHER_MAX_DAYS", "7"))
DEFAULT_FORECAST_DAYS = 5

USER_AGENT = "weather-app/1.0 (educational project)"
