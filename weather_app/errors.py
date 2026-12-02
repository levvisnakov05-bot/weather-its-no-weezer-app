class WeatherAppError(Exception):
    pass


class NetworkError(WeatherAppError):
    pass


class ApiError(WeatherAppError):
    pass


class CityNotFoundError(WeatherAppError):
    pass


class CacheError(WeatherAppError):
    pass
