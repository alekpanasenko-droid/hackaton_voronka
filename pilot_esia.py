"""Demo identity provider. Live ESIA requires an approved server-side adapter."""

VERIFICATION_LABELS = {
    "identity": "Личность",
    "organization": "Компания или ИП",
    "authority": "Полномочия представителя",
    "experience": "Профессиональный опыт",
}

OUTCOME_LABELS = {
    "success": "Демо-верификация",
    "cancelled": "Подтверждение отменено",
    "unavailable": "Сервис недоступен",
}

ORGANIZATION_FORMATS = {"Как ИП", "В составе команды"}


def demo_esia(previous, role, profile, outcome):
    if outcome not in OUTCOME_LABELS:
        raise ValueError("Выберите результат демо-верификации.")
    verification = {**previous, "attempt": outcome}
    if outcome != "success":
        return verification
    attributes = ["identity"]
    if role == "customer" or profile.get("format") in ORGANIZATION_FORMATS:
        attributes += ["organization", "authority"]
    for attribute in attributes:
        verification[attribute] = {"status": "demo", "source": "Демо Госуслуг"}
    return verification
