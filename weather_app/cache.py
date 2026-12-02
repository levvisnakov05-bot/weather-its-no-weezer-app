import contextlib
import json
import os
import time

from . import config
from .errors import CacheError


def make_key(lat: float, lon: float, days: int) -> str:
    return f"{round(lat, 2)}_{round(lon, 2)}_{days}"


def _path_for(key: str) -> str:
    return os.path.join(config.CACHE_DIR, f"{key}.json")


def get(key: str) -> dict | None:
    path = _path_for(key)
    try:
        with open(path, "r", encoding="utf-8") as file:
            record = json.load(file)
        saved_at = float(record["timestamp"])
        payload = record["payload"]
        if not isinstance(payload, dict):
            raise CacheError("в кэше хранится не объект")
        if time.time() - saved_at > config.CACHE_TTL_SECONDS:
            return None
        return payload
    except CacheError:
        return None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def put(key: str, payload: dict) -> None:
    path = _path_for(key)
    tmp_path = path + ".tmp"

    try:
        os.makedirs(config.CACHE_DIR, exist_ok=True)
        record = {"timestamp": time.time(), "payload": payload}
        with open(tmp_path, "w", encoding="utf-8") as file:
            json.dump(record, file, ensure_ascii=False)
        os.replace(tmp_path, path)
    except (OSError, TypeError, ValueError):
        return
    finally:
        if os.path.exists(tmp_path):
            with contextlib.suppress(OSError, ValueError):
                os.remove(tmp_path)
