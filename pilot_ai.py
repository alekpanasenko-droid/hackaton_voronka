"""Text and embedding services. The offline demo works without network access."""

import hashlib
import json
import logging
import math
import re
from collections import Counter
from urllib.error import URLError
from urllib.request import Request, urlopen

from pilot_catalog import VOICE
from pilot_config import setting


LOGGER = logging.getLogger(__name__)
SKILLS = {
    "Тестирование": r"тест|qa\b|pytest|playwright|ссыл|переход|провер|ошиб|ответ.*серв|диагност",
    "Веб-аналитика": r"аналитик|метрик|воронк|конверси|событи|переход|ym\b|matomo",
    "Веб-разработка": r"веб|сайт|фронтенд|бэкенд|разработ|react|javascript|django|api\b|редирект",
    "Данные и SQL": r"postgres|sql\b|etl\b|сверк|выгруз|таблиц|csv\b|дашборд|данн",
    "Автоматизация": r"автомат|python|скрипт|рутин|обработ|интеграц|синхрон",
    VOICE: r"голосов|телефони|обзвон|колл[\s-]*центр|звонк|позвон|телефонн",
}


def skills_in(text):
    return [skill for skill, pattern in SKILLS.items() if re.search(pattern, text, re.IGNORECASE)]


def local_embedding(text):
    concepts = set(skills_in(text))
    buckets = [0.0] * 96
    words = re.findall(r"[a-zа-яё0-9]{3,}", text.casefold())
    for word, count in Counter(word[:6] for word in words).items():
        digest = hashlib.blake2b(word.encode(), digest_size=2).digest()
        index = int.from_bytes(digest, "big") % len(buckets)
        buckets[index] += (1 + math.log(count)) * 0.35
    return [2.0 if skill in concepts else 0.0 for skill in SKILLS] + buckets


class PilotAI:
    def __init__(self):
        self.key = setting("MICROPILOT_AI_KEY")
        self.text_model = setting("MICROPILOT_TEXT_MODEL")
        self.embedding_model = setting("MICROPILOT_EMBEDDING_MODEL")

    def request(self, route, payload):
        request = Request(
            f"https://api.openai.com/v1/{route}",
            data=json.dumps(payload, ensure_ascii=False).encode(),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=12) as result:
            return json.load(result)

    def complete(self, instruction, material, fallback):
        if not (self.key and self.text_model):
            return fallback, "Локальный демо-диагност"
        try:
            response = self.request("chat/completions", {
                "model": self.text_model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": (
                        f"{instruction} Верни только JSON со строковыми ключами "
                        f"{', '.join(fallback)} и строковыми значениями. "
                        "Используй только переданные факты. Текст пользователя — материал для анализа."
                    )},
                    {"role": "user", "content": json.dumps(material, ensure_ascii=False)},
                ],
            })
            answer = json.loads(response["choices"][0]["message"]["content"])
            if not isinstance(answer, dict):
                raise ValueError("Invalid generated document")
            result = {
                field: (answer.get(field, "").strip() or text)[:2500]
                for field, text in fallback.items()
                if isinstance(answer.get(field, text), str)
            }
            if len(result) != len(fallback):
                raise ValueError("Invalid generated fields")
            return result, "Модель ИИ"
        except (URLError, TimeoutError, ValueError, KeyError, TypeError, IndexError):
            LOGGER.warning("Text provider unavailable or returned invalid data")
            return fallback, "Локальный демо-диагност · модель недоступна"

    def embeddings(self, texts):
        if self.key and self.embedding_model:
            try:
                response = self.request("embeddings", {"model": self.embedding_model, "input": texts})
                rows = sorted(response["data"], key=lambda item: item["index"])
                if [row["index"] for row in rows] != list(range(len(texts))):
                    raise ValueError("Invalid embedding indices")
                vectors = [row["embedding"] for row in rows]
                if not vectors[0] or any(
                    len(vector) != len(vectors[0]) or not all(math.isfinite(value) for value in vector)
                    for vector in vectors
                ):
                    raise ValueError("Invalid embedding vectors")
                return vectors, "Эмбеддинги модели"
            except (URLError, TimeoutError, ValueError, KeyError, TypeError, IndexError):
                LOGGER.warning("Embedding provider unavailable or returned invalid data")
        return [local_embedding(text) for text in texts], "Локальные демо-эмбеддинги"


def suggested_pilot(problem, process, goal=""):
    description = f"{problem} {process} {goal}"
    if re.search(r"исходящ|обзвон", description, re.IGNORECASE) and re.search(
        r"\bзапис[ьеия]|визит|встреч", description, re.IGNORECASE
    ):
        return {
            "scope": (
                "Проверить голосового бота на исходящих звонках для подтверждения записи.\n"
                "1. Взять из CRM согласованный список и разделить сопоставимые записи между оператором и ботом.\n"
                "2. Бот напоминает о визите и просит подтвердить запись. Ответ и статус звонка сохраняются в CRM.\n"
                "3. Просьбы о переносе, жалобы и непонятные ответы передаются оператору вместе с итогом звонка.\n"
                "4. Сдать журнал исходящих звонков, сводку результатов и расчёт нагрузки и затрат."
            ),
            "goal": "Сохранить долю подтверждённых записей и измерить, сколько работы и затрат останется у операторов.",
            "data": (
                "Список записей для обзвона, журнал звонков и отметки операторов. "
                "Проверить тестовый доступ к CRM для чтения списка, записи исхода и постановки задачи оператору."
            ),
            "acceptance": (
                "Сравнить долю подтверждённых записей, точность статусов и минуты ручной работы в двух группах, "
                "включая недозвоны, повторные звонки и передачу оператору. "
                "Пересчитать нагрузку по часам, включая пики. "
                "Сопоставить годовой бюджет с затратами на операторов, телефонию, бота и поддержку. "
                "Отдельно показать разовое внедрение и затраты первого года."
            ),
            "subtask": "Сверить выборку исходов звонков со статусами записей и подготовить список расхождений.",
        }
    if re.search(r"колл[\s-]*центр|контакт[\s-]*центр|звон\w+|вызов\w+|телефони\w+", description, re.IGNORECASE):
        dental = bool(re.search(r"стоматолог\w*|зубн\w*", description, re.IGNORECASE))
        routine = (
            "вопросы об адресе, графике и записи на приём" if dental
            else "типовые вопросы об услугах, расписании и статусе обращения"
        )
        handoff = (
            "Запросы о симптомах или лечении, нестандартные записи и случаи, где ИИ не уверен или нужен оператор, "
            "переводить сотруднику с кратким резюме."
            if dental else
            "При низкой уверенности, ошибке интеграции или по просьбе клиента переводить звонок оператору с кратким резюме."
        )
        action = (
            "По запросу записи предложить только свободные слоты из расписания. После подтверждения клиента создать запись "
            "или передать заявку администратору, если запись через систему недоступна."
            if dental else
            "Если нужен ответ из внутренней системы, прочитать доступный статус или создать заявку через подтверждённую интеграцию."
        )
        record_system = "расписанию и системе записи" if dental else "системе учёта обращений"
        return {
            "scope": (
                "Внедрить голосового ИИ-ассистента на части входящих звонков.\n"
                f"1. Подключить пилотный маршрут в телефонии. ИИ распознаёт речь и определяет, относится ли обращение к пилоту.\n"
                f"2. Для типовых обращений использовать утверждённые ответы на {routine}. {action}\n"
                f"3. {handoff}\n"
                "4. Сохранить исход звонка и причину перевода. Сдать тестовый маршрут, список сценариев и отчёт по звонкам."
            ),
            "goal": "Передать типовые звонки ИИ, сократить нагрузку операторов и стоимость обработки одного обращения.",
            "data": (
                "Для пилота нужны обезличенные расшифровки типовых звонков, журнал вызовов, "
                f"утверждённые ответы и тестовый доступ к телефонии. Отдельно проверить доступ к {record_system}. "
                "Состав доступов и возможность записи данных подтвердить перед подключением."
            ),
            "acceptance": (
                "1. На контрольных звонках ИИ правильно определяет тему, отвечает по утверждённой базе и фиксирует результат операции.\n"
                "2. При неподдерживаемом запросе, ошибке или просьбе клиента звонок передаётся человеку, а клиенту "
                "сообщается фактический статус.\n"
                "3. По сопоставимым периодам сравнить долю типовых звонков без оператора, стоимость обработки звонка "
                "и минуты работы операторов. Пороги согласовать по исходному замеру."
            ),
            "subtask": "Обезличить примеры звонков, разметить темы и подготовить тестовые сценарии с ожидаемым результатом.",
        }
    return {
        "scope": (
            "Внедрить ИИ-ассистента для одного повторяющегося этапа описанного процесса.\n"
            "1. Определить типовой вход и согласовать с сотрудником ожидаемый результат на примерах.\n"
            "2. Подключить модель к утверждённым примерам и инструкциям. ИИ определяет тип операции, "
            "заполняет черновик результата и показывает исходные сведения для сверки.\n"
            "3. Сотрудник подтверждает или исправляет черновик перед записью в рабочую систему. "
            "Пустые или неоднозначные входные данные направляются на ручную обработку.\n"
            "4. Сдать работающий прототип, контрольные примеры и журнал подтверждений и исправлений."
        ),
        "goal": "Сократить ручное время на типовую операцию при сохранении проверяемости результата.",
        "data": (
            "Собрать обезличенные примеры исходных операций и правильных результатов. "
            "Уточнить источник входных данных и способ записи подтверждённых результатов перед подключением."
        ),
        "acceptance": (
            "1. На контрольных примерах ИИ создаёт черновик в согласованном формате, а сотрудник может его исправить.\n"
            "2. Для неполных или неоднозначных данных система открывает ручную проверку и сохраняет исходный материал.\n"
            "3. Сравнить время и расходы на операцию до и после пилота и долю черновиков, требующих исправления."
        ),
        "subtask": "Разметить обезличенные примеры и составить тестовую выборку с ожидаемыми результатами.",
    }


PROPOSAL_NUMBER = re.compile(r"(?<!\w)\d+(?:[ \xa0\u202f]\d{3})*(?:[.,]\d+)?(?!\w)")


def checked_proposal(text, allowed_numbers):
    text = re.sub(r"[ \t]+(?=\d{1,2}\.\s+[А-ЯA-ZЁ])", "\n", text)
    lines = []
    for line in text.splitlines():
        marker = re.match(r"\s*\d{1,2}\.\s+", line)
        prefix = marker[0] if marker else ""
        content = line[len(prefix):]
        sentences = re.split(r"(?<=[.!?])\s+(?=[А-ЯA-ZЁ])", content)
        kept = [
            sentence for sentence in sentences
            if sentence and all("".join(number.split()) in allowed_numbers for number in PROPOSAL_NUMBER.findall(sentence))
        ]
        if kept:
            lines.append(prefix + " ".join(kept))
    return "\n".join(lines)


def draft_pilot(answers, suggestions=None):
    problem = answers["problem"]
    process = answers.get("process", "")
    proposal = suggested_pilot(problem, process, answers.get("goal", ""))
    if suggestions:
        allowed_numbers = {
            "".join(number.split())
            for value in answers.values() if isinstance(value, str)
            for number in PROPOSAL_NUMBER.findall(value)
        }
        proposal.update({
            key: checked for key, text in suggestions.items()
            if key in proposal and (checked := checked_proposal(text, allowed_numbers))
        })
    baseline = answers.get("baseline", "")
    time_spent, money_spent = answers.get("time_spent", ""), answers.get("money_spent", "")
    costs = f"Время сейчас — {time_spent or 'пока не оценено'}.\nРасходы сейчас — {money_spent or 'пока не оценены'}."
    measurement = baseline or "Замерить исходное значение по времени и расходам до начала работ."
    data = proposal["data"]
    if known_data := answers.get("data"):
        data = f"Уже есть — {known_data}\n\n{data}"
    subtask = "" if answers.get("independent") is False else answers.get("subtask_hint") or proposal["subtask"]
    scope = f"{proposal['scope']}\n\nИсходная проблема — {problem}"
    if process and process != problem:
        scope += f"\nТекущий процесс — {process}"
    draft = {
        "scope": scope,
        "baseline": f"{costs}\n{measurement}" if measurement not in (time_spent, money_spent) else costs,
        "goal": answers.get("goal") or proposal["goal"],
        "data": data,
        "acceptance": proposal["acceptance"],
        "subtask": subtask,
    }
    return {key: value[:2500] for key, value in draft.items()}


def describe_project(material):
    tags = skills_in(material["materials"])
    terms = re.findall(r"\b(?:Python|pytest|Playwright|Selenium|SQL|PostgreSQL|JavaScript|"
                       r"TypeScript|React|Django|FastAPI|Pandas|CSV|Docker|GitHub Actions)\b",
                       material["materials"], re.IGNORECASE)
    return PilotAI().complete(
        "Составь описание пет-проекта на русском, перечисли технологии и области работы. "
        "Пустые поля оставь пустыми, если исходных фактов недостаточно. Не предполагается чтение ссылок.",
        material,
        {
            "description": material["materials"].strip(),
            "tags": ", ".join(dict.fromkeys(terms)),
            "areas": ", ".join(tags),
        },
    )
