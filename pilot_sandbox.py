import csv
import io
import random


REVIEW_ITEMS = (
    "Результат проверен на согласованной тестовой выборке",
    "Фактические показатели сверены с критериями приёмки",
    "Материалы и шаги проверки доступны заказчику",
)

PRACTICE = [("101", 200), ("102", 404), ("103", 302), ("104", 503), ("105", 200)]


def new_holdout():
    generator = random.SystemRandom()
    statuses = [200, 201, 301, 302, 307, 400, 404, 429, 502, 503]
    generator.shuffle(statuses)
    return list(zip(map(str, range(201, 211)), statuses))


def sample_csv(rows):
    result = io.StringIO()
    writer = csv.writer(result, lineterminator="\n")
    writer.writerow(["id", "status"])
    writer.writerows(rows)
    return result.getvalue()


def grade_sample(rows, submitted_ids, submitted_percent):
    expected = {key for key, status in rows if status >= 400}
    actual = {part.strip() for part in submitted_ids.replace(",", " ").split()}
    percent = len(expected) * 100 / len(rows)
    passed = actual == expected and submitted_percent == percent
    return {
        "passed": passed,
        "summary": (
            "Указаны все ошибочные строки и их точная доля на отдельной выборке."
            if passed else "Список ошибочных строк или их доля не совпадают с контрольным ответом."
        ),
    }
