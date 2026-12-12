import re
from base64 import b64encode
from datetime import datetime, timezone
from pathlib import Path

from pilot_catalog import checked_case
from pilot_esia import demo_esia
from pilot_matching import candidates
from pilot_payments import demo_refund, demo_release, estimate
from pilot_sandbox import REVIEW_ITEMS


EGRUL_UPLOAD_LIMIT_MB = 5
EGRUL_INVITATION_REQUIRED = "Чтобы приглашать исполнителей в демо, загрузите выписку ЕГРЮЛ в разделе «Профиль»."
DEMO_COMPANY_INN = "1234567890"
DEMO_EXTRACT_PATH = Path(__file__).with_name("static") / "demo-egrul.pdf"


class PilotError(ValueError):
    pass


STAGES = {
    "agreement": "Согласование условий",
    "reserved": "Оплата зарезервирована",
    "submitted": "Результат на проверке",
    "revision": "На доработке",
    "reviewed": "Наставник проверил",
    "accepted": "Заказчик принял работу",
    "paid": "Выплата распределена",
    "refunded": "Резерв возвращён",
}


def require(condition, message):
    if not condition:
        raise PilotError(message)


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def verify(document, role, outcome):
    profile = document["profiles"].get(role)
    require(profile, "Сначала создайте профиль.")
    require(role != "customer", "Для компании загрузите выписку из ЕГРЮЛ.")
    previous = document["verification"].get(role, {})
    document["verification"][role] = demo_esia(previous, profile, outcome)


def verified(document, role, attribute):
    return document["verification"].get(role, {}).get(attribute, {}).get("status") == "demo"


def verified_experience(document, role, source):
    document["verification"].setdefault(role, {})["experience"] = {"status": "demo", "source": source}


def company_extract(document):
    return document["verification"].get("customer", {}).get("egrul_extract")


def require_company_inn(inn):
    require(re.fullmatch(r"[0-9]{10}", inn), "Введите ИНН юридического лица из 10 цифр.")


def submit_company_extract(document, inn, filename, content):
    require(document["profiles"].get("customer"), "Сначала создайте профиль компании.")
    require_company_inn(inn)
    require(filename.lower().endswith(".pdf") and content.startswith(b"%PDF-"),
            "Прикрепите выписку в формате PDF.")
    require(len(content) <= EGRUL_UPLOAD_LIMIT_MB * 1024 * 1024,
            f"Размер выписки должен быть не больше {EGRUL_UPLOAD_LIMIT_MB} МБ.")
    document["verification"]["customer"] = {"egrul_extract": {
        "status": "pending",
        "inn": inn,
        "filename": filename,
        "pdf_base64": b64encode(content).decode("ascii"),
        "submitted_at": timestamp(),
    }}


def create_demo_customer(document):
    pdf = DEMO_EXTRACT_PATH.read_bytes()
    document["profiles"]["customer"] = {
        "company": "Кубань Онлайн", "email": "team@example.com", "inn": DEMO_COMPANY_INN,
    }
    submit_company_extract(document, DEMO_COMPANY_INN, DEMO_EXTRACT_PATH.name, pdf)
    company_extract(document)["demo"] = True


def invite(document, candidate):
    require(company_extract(document), EGRUL_INVITATION_REQUIRED)
    require(not document["pilot"], "По заявке уже выбрана сделка.")
    match = next((item for item in document["task"].get("matches", []) if item["candidate"] == candidate), None)
    require(match, "Кандидат отсутствует в текущей подборке.")
    require(candidate not in document["offers"], "Приглашение уже отправлено.")
    document["offers"][candidate] = {"match": match, "messages": [], "reply": ""}


def invitation_chat_closed_reason(document, candidate):
    offer = document["offers"].get(candidate)
    if not offer:
        return "Чат доступен после отправки приглашения."
    if offer["reply"] == "declined":
        return "Исполнитель отклонил приглашение."
    if document["pilot"] and document["pilot"]["candidate"] != candidate:
        return "Обсуждение завершено. Выбран другой исполнитель."
    return ""


def post_message(document, candidate, actor, message):
    role, identity = actor
    offer = document["offers"].get(candidate)
    require(offer and actor in {("customer", "customer"), ("contractor", candidate)},
            "Чат доступен участникам приглашения.")
    reason = invitation_chat_closed_reason(document, candidate)
    require(not reason, reason)
    body = message.strip()
    require(body, "Введите сообщение.")
    offer["messages"].append({"role": role, "author": identity, "body": body, "at": timestamp()})


def respond(document, candidate, decision):
    offer = document["offers"].get(candidate)
    require(offer and not document["pilot"], "Приглашение больше недоступно.")
    require(decision in {"accepted", "declined"}, "Неизвестный ответ на приглашение.")
    offer["reply"] = decision


def open_pilot(document, candidate):
    offer = document["offers"].get(candidate)
    require(offer and not document["pilot"], "Выберите приглашённого исполнителя.")
    require(offer["reply"] == "accepted", "Исполнитель должен принять приглашение.")
    draft = document["task"]["draft"]
    match = offer["match"]
    junior = match["junior"]
    document["pilot"] = {
        "candidate": candidate, "status": "agreement", "terms": {}, "agreed": [],
        "proposal": {
            "scope": draft["subtask"] if junior else draft["scope"],
            "acceptance": (
                "В таблице отражены все строки согласованной выборки. "
                "Наставник сверяет выводы и шаги воспроизведения."
            ) if junior else draft["acceptance"],
            "sample": draft["data"], "baseline": draft["baseline"],
            "days": match["days"], "budget": match["budget"],
        },
        "submissions": [], "history": [{"status": "agreement", "at": timestamp()}],
    }


def save_terms(document, terms):
    pilot = document["pilot"]
    require(pilot["status"] == "agreement", "Условия уже зафиксированы.")
    require(all(terms[key].strip() for key in ("scope", "sample", "acceptance", "baseline")),
            "Заполните объём, исходную метрику, тестовую выборку и критерии приёмки.")
    require(1 <= terms["days"] <= 365 and 1 <= terms["budget"] <= 1_000_000
            and 0 <= terms["mentor_percent"] <= 100, "Проверьте срок, сумму и долю наставника.")
    mentor = document["profiles"].get("mentor")
    require(mentor and verified(document, "mentor", "identity") and verified(document, "mentor", "experience"),
            "Наставник должен подтвердить личность и руководящий опыт в деморежиме.")
    full_terms = {**terms, "mentor": mentor["name"]}
    if pilot["terms"] != full_terms:
        pilot["terms"] = full_terms
        pilot["agreed"] = ["customer"]
    elif "customer" not in pilot["agreed"]:
        pilot["agreed"].append("customer")


def agree_terms(document, actor):
    role, identity = actor
    pilot = document["pilot"]
    require(pilot["status"] == "agreement" and pilot["terms"], "Дождитесь сохранения условий.")
    if role == "contractor":
        require(identity == pilot["candidate"], "Условия подтверждает выбранный исполнитель.")
        if identity == "contractor":
            require(verified(document, "contractor", "identity"), "Сначала подтвердите личность в деморежиме.")
    else:
        require(role == "mentor" and verified(document, "mentor", "experience"),
                "Условия подтверждает наставник с проверенным опытом.")
    if role not in pilot["agreed"]:
        pilot["agreed"].append(role)


def set_stage(pilot, stage):
    pilot["status"] = stage
    pilot["history"].append({"status": stage, "at": timestamp()})


def reserve(document):
    pilot = document["pilot"]
    require(pilot["status"] == "agreement" and set(pilot["agreed"]) == {"customer", "contractor", "mentor"},
            "Для резервирования нужно согласие заказчика, исполнителя и наставника.")
    terms = pilot["terms"]
    pilot["escrow"] = estimate(terms["budget"], terms["mentor_percent"])
    set_stage(pilot, "reserved")


def update_team(document, member):
    profile = candidates(document).get(member)
    require(profile and profile["level"] == "Джун" and any(item["verified"] for item in profile["evidence"]),
            "Выберите джуна с подтверждённым навыком.")
    if member not in document["team"]:
        document["team"].append(member)


def assign_work(document, candidate, skill, assignment):
    pilot = document["pilot"]
    require(pilot["status"] in {"reserved", "revision"}, "Назначение доступно после резервирования.")
    require(candidate == pilot["candidate"], "Назначьте работу выбранному исполнителю.")
    profile = candidates(document)[candidate]
    require(skill in profile["skills"] and assignment.strip(), "Укажите задачу и навык исполнителя.")
    if profile["level"] == "Джун":
        require(any(item["verified"] and skill in item["skills"] for item in profile["evidence"]),
                "Выберите навык джуна, подтверждённый тестом или кейсом.")
    pilot["assignment"] = {"skill": skill, "scope": assignment.strip()}
    if profile["level"] == "Джун":
        update_team(document, candidate)


def submit_work(document, candidate, result):
    pilot = document["pilot"]
    require(candidate == pilot["candidate"] and pilot["status"] in {"reserved", "revision"},
            "Только выбранный исполнитель может сдать работу на этом этапе.")
    match = document["offers"][candidate]["match"]
    require(not match["junior"] or pilot.get("assignment"), "Дождитесь назначения подзадачи наставником.")
    require(all(result[key].strip() for key in ("contribution", "metrics", "material")),
            "Укажите личный вклад, фактические показатели и материал для проверки.")
    pilot["submissions"].append({**result, "at": timestamp()})
    set_stage(pilot, "submitted")


def review_work(document, checks, note):
    pilot = document["pilot"]
    require(pilot["status"] == "submitted", "Дождитесь сдачи результата.")
    require(set(checks) == set(REVIEW_ITEMS) and note.strip(), "Пройдите весь чек-лист и опишите проверку.")
    pilot["submissions"][-1]["review"] = {"checks": checks, "note": note.strip(), "at": timestamp()}
    set_stage(pilot, "reviewed")


def request_revision(document, role, reason):
    pilot = document["pilot"]
    allowed_stage = {"mentor": "submitted", "customer": "reviewed"}.get(role)
    require(pilot["status"] == allowed_stage and reason.strip(), "Укажите причину доработки на этапе проверки.")
    pilot["submissions"][-1]["revision"] = {"role": role, "reason": reason.strip(), "at": timestamp()}
    set_stage(pilot, "revision")


def accept_work(document):
    pilot = document["pilot"]
    require(pilot["status"] == "reviewed", "Перед приёмкой результат должен проверить наставник.")
    candidate = pilot["candidate"]
    result = pilot["submissions"][-1]
    match = document["offers"][candidate]["match"]
    skills = [pilot["assignment"]["skill"]] if pilot.get("assignment") else match["required"]
    case = checked_case(
        "Коммерческий кейс · микропилот", skills,
        f"Личный вклад: {result['contribution']}\nФактический результат: {result['metrics']}",
        "Приёмка демо-пилота",
    )
    document["cases"].setdefault(candidate, []).append(case)
    if candidate == "contractor":
        verified_experience(document, "contractor", case["source"])
    set_stage(pilot, "accepted")


def release(document):
    pilot = document["pilot"]
    require(pilot["status"] == "accepted", "Выплата доступна после приёмки.")
    pilot["settlement"] = demo_release(pilot["escrow"])
    set_stage(pilot, "paid")


def refund(document, reason):
    pilot = document["pilot"]
    require(pilot["status"] in {"reserved", "revision"} and reason.strip(),
            "Укажите причину возврата до приёмки. На проверке сначала верните работу на доработку.")
    pilot["settlement"] = {**demo_refund(pilot["escrow"]), "reason": reason.strip()}
    set_stage(pilot, "refunded")
