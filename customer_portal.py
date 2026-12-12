from dataclasses import asdict
from math import isfinite
import logging
import os
import re
import secrets
from uuid import uuid4

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from matching import SKILLS, YandexEmbeddings, infer_skills, rank_profiles, skill_labels
from pilot_store import DatabaseError, PilotStore, reached_target


EXAMPLE_PROBLEM = "Теряем 15% пользователей при переходе на сайт"
DRAFT_FIELDS = {"goal": "Цель", "data": "Доступные данные", "criterion": "Критерий приёмки"}
DRAFT_LIMITS = {"goal": 1000, "data": 500, "criterion": 500}
CONTACT_FIELDS = {"company": "Название компании", "email": "Рабочая почта", "metric": "Показатель KPI"}
logger = logging.getLogger(__name__)


def session_owner():
    if "pilot_owner" not in st.session_state:
        st.session_state.pilot_owner = secrets.token_urlsafe(24)
    return st.session_state.pilot_owner


def portal_state():
    if "customer_portal" not in st.session_state:
        prior = st.session_state.get("customer_profile", {})
        old_draft = st.session_state.get("saved_pilot_draft", {})
        problem = prior.get("problem", "")
        draft = {key: old_draft.get("Данные" if key == "data" else label, "") for key, label in DRAFT_FIELDS.items()}
        st.session_state.customer_portal = {
            "step": "brief" if problem else "task",
            "problem": problem,
            "draft": draft if any(draft.values()) else initial_draft(problem),
            "required": [],
            "preferred": suggested_skills(problem),
            "contact": {"company": prior.get("company", ""), "email": prior.get("email", "")},
            "request_id": uuid4().hex,
        }
    return st.session_state.customer_portal


def initial_draft(problem):
    if problem.casefold().rstrip(".") == EXAMPLE_PROBLEM.casefold():
        return {
            "goal": "Найти причину потерь пользователей при переходе на сайт.",
            "data": "События веб-аналитики и ответы сервера за согласованный период.",
            "criterion": "Сравнить долю потерянных переходов до и после пилота на одной выборке.",
        }
    return {"goal": problem, "data": "", "criterion": ""}


def suggested_skills(problem):
    if problem.casefold().rstrip(".") == EXAMPLE_PROBLEM.casefold():
        return ["analytics", "testing"]
    return list(infer_skills(problem))


def config_value(name):
    if value := os.getenv(name):
        return value.strip()
    try:
        return str(st.secrets.get(name, "")).strip()
    except StreamlitSecretNotFoundError:
        return ""


def field_value(payload, key, label, limit, required=True):
    value = payload.get(key, "")
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"Поле «{label}» допускает до {limit} символов.")
    value = value.strip()
    if not value and required:
        raise ValueError(f"Заполните поле «{label}».")
    return value


def skill_values(payload, key):
    selected = payload.get(key, [])
    if not isinstance(selected, list) or len(selected) > len(SKILLS) or any(
        not isinstance(value, str) or value not in SKILLS for value in selected
    ):
        raise ValueError("Выберите навыки из списка.")
    return list(dict.fromkeys(selected))


def number_value(value):
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Введите числовое значение показателя KPI.") from None
    if not isfinite(number) or abs(number) > 1e12:
        raise ValueError("Введите конечное значение KPI по модулю до 1 трлн.")
    return number


def public_pilot(data):
    return {
        **{key: data[key] for key in ("name", "demo", "metric", "target", "direction", "result", "report", "status")},
        "reached": reached_target(data),
    }


def portal_data():
    state = portal_state()
    data = {key: value for key, value in state.items() if key not in {"request_id", "pilot_id"}}
    return {**data, "skills": {key: value[0] for key, value in SKILLS.items()}, "example": EXAMPLE_PROBLEM}


def handle_customer_event(event):
    if not isinstance(event, dict) or not isinstance(event.get("id"), str) or len(event["id"]) > 64:
        return False
    state = portal_state()
    if state.get("lastEvent") == event["id"]:
        return False
    state.update(lastEvent=event["id"], error="")
    try:
        update_portal(state, event.get("action"), event.get("payload"))
    except (DatabaseError, OSError) as error:
        logger.warning("Pilot storage unavailable (%s)", type(error).__name__)
        state["error"] = "Хранилище временно недоступно. Повторите действие через несколько секунд."
    except ValueError as error:
        state["error"] = str(error)
    return True


def update_portal(state, action, payload):
    if not isinstance(payload, dict):
        raise ValueError("Не удалось прочитать данные формы. Заполните её повторно.")
    step = state["step"]
    if action == "home":
        st.session_state.pop("open_workflow", None)
        return
    if action == "next" and step == "task":
        problem = field_value(payload, "problem", "Описание проблемы", 1000)
        if state["problem"] != problem:
            state.update(problem=problem, draft=initial_draft(problem), required=[], preferred=suggested_skills(problem))
        state["step"] = "brief"
        return
    if action == "back" and step in {"brief", "matches", "contact"}:
        if step == "brief":
            state.update(
                draft={key: field_value(payload, key, label, DRAFT_LIMITS[key], required=False) for key, label in DRAFT_FIELDS.items()},
                required=skill_values(payload, "required"), preferred=skill_values(payload, "preferred"),
            )
        state["step"] = {"brief": "task", "matches": "brief", "contact": "matches"}[step]
        return
    if action == "search" and step == "brief":
        draft = {key: field_value(payload, key, label, DRAFT_LIMITS[key], required=key == "goal") for key, label in DRAFT_FIELDS.items()}
        required = skill_values(payload, "required")
        preferred = [skill for skill in skill_values(payload, "preferred") if skill not in required]
        state.update(draft=draft, required=required, preferred=preferred)
        query = "\n".join((
            f"Навыки: {', '.join(skill_labels(required + preferred))}", f"Цель: {draft['goal']}",
            *([f"Проблема: {state['problem']}"] if draft["goal"] != state["problem"] else []),
            *(f"{DRAFT_FIELDS[key]}: {draft[key]}" for key in ("data", "criterion") if draft[key]),
        ))
        folder, key = config_value("YANDEX_FOLDER_ID"), config_value("YANDEX_API_KEY")
        embeddings = YandexEmbeddings(folder, key) if folder and key else None
        matches, mode = rank_profiles(query, required, preferred, PilotStore().catalog(session_owner()), embeddings)
        state.update(step="matches", matches=[asdict(match) for match in matches], mode=mode)
        for match in state["matches"]:
            profile = match["profile"]
            profile["portfolio"] = next((case for case in profile.pop("cases") if case["kind"] == "pet"), None)
        return
    if action == "choose" and step == "matches":
        if not any(match["profile"]["id"] == payload.get("contractor") for match in state["matches"]):
            raise ValueError("Выберите исполнителя из списка подбора.")
        state.update(step="contact", selection=payload["contractor"])
        return
    if action == "create" and step == "contact":
        contact = {key: field_value(payload, key, label, 254 if key == "email" else 120) for key, label in CONTACT_FIELDS.items()}
        if not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", contact["email"]):
            raise ValueError("Проверьте рабочую почту, например team@example.com.")
        target = number_value(payload.get("target"))
        direction = payload.get("direction")
        if direction not in ("min", "max"):
            raise ValueError("Выберите условие достижения KPI.")
        owner, store = session_owner(), PilotStore()
        brief = "\n".join((state["problem"], *(f"{label}: {state['draft'][key]}" for key, label in DRAFT_FIELDS.items() if state["draft"][key])))
        pilot_id = store.create_pilot(owner, state["request_id"], state["selection"], contact["company"],
                                      contact["email"], brief, contact["metric"], direction, target)
        state.update(step="pilot", contact=contact, pilot_id=pilot_id, pilot=public_pilot(store.customer_pilot(owner, pilot_id)))
        return
    if step == "pilot" and action in {"refresh", "simulate", "accept", "reject"}:
        owner, pilot_id, store = session_owner(), state["pilot_id"], PilotStore()
        if action == "simulate":
            store.submit_demo_report(owner, pilot_id)
        if action in {"accept", "reject"}:
            store.decide(owner, pilot_id, accepted=action == "accept")
        state["pilot"] = public_pilot(store.customer_pilot(owner, pilot_id))
        return
    if step == "pilot" and action == "new" and state["pilot"]["status"] in {"accepted", "rejected"}:
        state.update(step="task", problem="", draft=initial_draft(""), required=[], preferred=[], request_id=uuid4().hex)
        for key in ("pilot", "pilot_id", "matches", "mode", "selection"):
            state.pop(key, None)
        return
    raise ValueError("Действие недоступно на этом шаге. Обновите страницу кабинета.")
