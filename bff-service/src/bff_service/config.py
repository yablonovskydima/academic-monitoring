import os

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

BFF_SERVICE_PORT = int(os.getenv("BFF_SERVICE_PORT", "8000"))


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Check your .env file.")
    return value


AUTH_SERVICE_URL = _required("AUTH_SERVICE_URL")
IMPORT_SERVICE_URL = _required("IMPORT_SERVICE_URL")
ML_SERVICE_URL = _required("ML_SERVICE_URL")
INSIGHTS_SERVICE_URL = _required("INSIGHTS_SERVICE_URL")

DOWNSTREAM_TIMEOUT_SECONDS = float(os.getenv("DOWNSTREAM_TIMEOUT_SECONDS", "10"))
