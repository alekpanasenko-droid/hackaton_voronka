"""Server-side client for the YandexGPT model used by the diagnostic chat."""

import json
import logging
from pathlib import Path

import requests
from dotenv import dotenv_values

from pilot_config import setting


LOGGER = logging.getLogger(__name__)
YANDEX_MODEL = "yandexgpt-5.1"
YANDEX_LABEL = "YandexGPT 5.1 Pro"
YANDEX_ENDPOINT = "https://ai.api.cloud.yandex.net/v1/chat/completions"
LOCAL_LABEL = "Локальный деморежим"
OFFLINE_LABEL = "Локальный деморежим · YandexGPT временно недоступна"


def yandex_credentials():
    folder_id, api_key = setting("YC_FOLDER_ID").strip(), setting("YC_API_KEY").strip()
    if folder_id and api_key:
        return folder_id, api_key
    if path := setting("MICROPILOT_YC_ENV_FILE"):
        try:
            values = dotenv_values(Path(path), encoding="utf-8-sig", interpolate=False)
        except (OSError, UnicodeError):
            LOGGER.warning("Yandex AI Studio configuration file could not be read")
        else:
            folder_id = folder_id or (values.get("YC_FOLDER_ID") or "").strip()
            api_key = api_key or (values.get("YC_API_KEY") or "").strip()
    return folder_id, api_key


class DiagnosticModel:
    def __init__(self):
        self.folder_id, self.api_key = yandex_credentials()

    @property
    def configured(self):
        return bool(self.folder_id and self.api_key)

    def complete(self, messages, fields, name, max_tokens):
        if not self.configured:
            return None
        try:
            response = requests.post(
                YANDEX_ENDPOINT,
                headers={
                    "Authorization": f"Api-Key {self.api_key}",
                    "OpenAI-Project": self.folder_id,
                    "x-data-logging-enabled": "false",
                },
                json={
                    "model": f"gpt://{self.folder_id}/{YANDEX_MODEL}",
                    "messages": messages,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": name,
                            "strict": True,
                            "schema": {
                                "type": "object",
                                "properties": fields,
                                "required": list(fields),
                                "additionalProperties": False,
                            },
                        },
                    },
                    "temperature": 0.2,
                    "max_tokens": max_tokens,
                },
                timeout=(5, 25),
                allow_redirects=False,
            )
            if response.status_code != 200:
                LOGGER.warning("Yandex AI Studio returned HTTP %s", response.status_code)
                return None
            answer = response.json()["choices"][0]["message"]["content"]
            if not isinstance(answer, str):
                raise ValueError("Missing completion")
            values = json.loads(answer)
            if not isinstance(values, dict) or set(values) != set(fields):
                raise ValueError("Invalid completion fields")
            for key, schema in fields.items():
                if not isinstance(values[key], str) or ("enum" in schema and values[key] not in schema["enum"]):
                    raise ValueError("Invalid completion value")
            return {key: value.strip() for key, value in values.items()}
        except (requests.RequestException, ValueError, KeyError, TypeError, IndexError):
            LOGGER.warning("Yandex AI Studio unavailable or returned invalid data")
            return None
