import sys

from . import cli
from .errors import ApiError, CityNotFoundError, NetworkError, WeatherAppError

EXIT_OK = 0
EXIT_NOT_FOUND = 1
EXIT_NETWORK = 2
EXIT_BAD_ARGS = 3


def _exit_code(error: WeatherAppError) -> int:
    if isinstance(error, CityNotFoundError):
        return EXIT_NOT_FOUND
    if isinstance(error, (NetworkError, ApiError)):
        return EXIT_NETWORK
    return EXIT_NOT_FOUND


def main(argv: list[str] | None = None) -> int:
    try:
        args = cli.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if exc.code is not None else EXIT_OK

    try:
        text = cli.run(args)
        print(text)
        return EXIT_OK
    except CityNotFoundError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return EXIT_NOT_FOUND
    except (NetworkError, ApiError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return EXIT_NETWORK
    except WeatherAppError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return _exit_code(exc)
    except Exception as exc:
        print(f"Непредвиденная ошибка: {exc}", file=sys.stderr)
        return EXIT_NOT_FOUND


if __name__ == "__main__":
    sys.exit(main())
