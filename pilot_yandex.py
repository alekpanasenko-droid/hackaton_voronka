"""Server-side chat client for YandexGPT and a local inference server."""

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
LOCAL_MODEL_LABEL = "Локальный ИИ"
LOCAL_MODEL_OFFLINE_LABEL = "Локальный деморежим · локальная модель временно недоступна"
DEFAULT_ENV_FILE = Path(__file__).with_name(".env")


def yandex_credentials():
    folder_id = credential_value(setting("YC_FOLDER_ID"), "replace_with_yandex_folder_id")
    api_key = credential_value(setting("YC_API_KEY"), "replace_with_yandex_api_key")
    if folder_id and api_key:
        return folder_id, api_key
    override_path = setting("MICROPILOT_YC_ENV_FILE").strip()
    path = Path(override_path).expanduser() if override_path else DEFAULT_ENV_FILE
    try:
        with path.open(encoding="utf-8-sig") as file:
            values = dotenv_values(stream=file, interpolate=False)
    except FileNotFoundError:
        if override_path:
            LOGGER.warning("Yandex AI Studio configuration file was not found")
    except (OSError, UnicodeError):
        LOGGER.warning("Yandex AI Studio configuration file could not be read")
    else:
        folder_id = folder_id or credential_value(values.get("YC_FOLDER_ID"), "replace_with_yandex_folder_id")
        api_key = api_key or credential_value(values.get("YC_API_KEY"), "replace_with_yandex_api_key")
    return folder_id, api_key


def credential_value(value, placeholder):
    value = (value or "").strip()
    return "" if value == placeholder else value


class DiagnosticModel:
    def __init__(self):
        local_model = setting("MICROPILOT_LOCAL_AI_MODEL").strip()
        folder_id, api_key = ("", "") if local_model else yandex_credentials()
        if folder_id and api_key:
            self.model_id = f"gpt://{folder_id}/{YANDEX_MODEL}"
            self.endpoint = YANDEX_ENDPOINT
            self.headers = {
                "Authorization": f"Api-Key {api_key}",
                "OpenAI-Project": folder_id,
                "x-data-logging-enabled": "false",
            }
            self.label = YANDEX_LABEL
            self.fallback_label = OFFLINE_LABEL
            self.timeout = (5, 25)
        else:
            self.model_id = local_model
            base_url = setting("MICROPILOT_LOCAL_AI_URL").strip() or "http://127.0.0.1:8080/v1"
            self.endpoint = base_url.rstrip("/") + "/chat/completions"
            self.headers = {}
            self.label = LOCAL_MODEL_LABEL
            self.fallback_label = LOCAL_MODEL_OFFLINE_LABEL
            self.timeout = (5, 90)

    @property
    def configured(self):
        return bool(self.model_id)

    def complete(self, messages, fields, name, max_tokens):
        if not self.configured:
            return None
        try:
            response = requests.post(
                self.endpoint,
                headers=self.headers,
                json={
                    "model": self.model_id,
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
                timeout=self.timeout,
                allow_redirects=False,
            )
            if response.status_code != 200:
                LOGGER.warning("Diagnostic model returned HTTP %s", response.status_code)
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
            LOGGER.warning("Diagnostic model unavailable or returned invalid data")
            return None
