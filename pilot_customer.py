import re

import streamlit as st

from pilot_ai import SKILLS, draft_pilot
from pilot_domain import invite, open_pilot, verified
from pilot_matching import rank
from pilot_payments import money
from pilot_trade_ui import chat, trade
from pilot_widgets import active_tab, edit_profile, evidence_list, field, value, verification_panel


EXAMPLE = {
    "problem": "Теряем 15% пользователей при переходе из каталога на сайт партнёра.",
    "process": "Пользователь нажимает кнопку в каталоге и переходит по ссылке на сайт партнёра.",
    "baseline": "15% переходов заканчиваются без открытия страницы за последние 14 дней.",
    "goal": "Сократить долю переходов без открытия страницы до 5% за 14 дней.",
    "data": "Обезличенные события кликов и ответы сервера для 20 тестовых переходов.",
    "independent": True,
}

DRAFT_FIELDS = {
    "scope": "Объём работ", "baseline": "Исходная метрика", "goal": "Желаемый результат",
    "data": "Доступные данные и выборка", "acceptance": "Критерии приёмки", "subtask": "Подзадача для джуна",
}


def registration(view):
    st.title("Кабинет заказчика")
    if st.button("Создать демо-профиль компании", type="primary"):
        edit_profile(view, "customer", {"company": "Кубань Онлайн", "email": "team@example.com"})
    with st.expander("Заполнить профиль компании"):
        with st.form("customer-registration"):
            company = field("Название компании")
            email = field("Рабочая почта", placeholder="team@example.com")
            if st.form_submit_button("Создать кабинет"):
                if not company or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                    st.error("Укажите название компании и почту в формате team@example.com.")
                else:
                    edit_profile(view, "customer", {"company": company, "email": email})


def task_editor(view):
    st.subheader("AI-диагност")
    data = view.data
    task = data["task"]
    if data["offers"]:
        st.caption("Черновик зафиксирован после отправки первого приглашения.")
        for key, label in DRAFT_FIELDS.items():
            if task["draft"][key]:
                value(label, task["draft"][key])
        return
    if st.button("Подставить демо-пример задачи"):
        st.session_state["diagnostic-example"] = True
        st.rerun()
    defaults = EXAMPLE if st.session_state.get("diagnostic-example") else task.get("answers", {})
    with st.form("customer-diagnostic"):
        answers = {
            "problem": field("Опишите проблему своими словами", defaults.get("problem", ""), multiline=True),
            "process": field("Как сейчас устроен процесс?", defaults.get("process", ""), multiline=True),
            "baseline": field("Что уже измерили и за какой период?", defaults.get("baseline", ""), multiline=True,
                              placeholder="Оставьте пустым, если замера ещё нет"),
            "goal": field("Какой результат хотите получить?", defaults.get("goal", ""), multiline=True),
            "data": field("Какие данные доступны для проверки?", defaults.get("data", ""), multiline=True),
            "independent": st.checkbox("Часть результата можно проверить отдельно",
                                       value=defaults.get("independent", False)),
        }
        if st.form_submit_button("Сформировать черновик ТЗ", type="primary"):
            if not all(answers[key] for key in ("problem", "process", "goal", "data")):
                st.error("Опишите проблему, текущий процесс, желаемый результат и доступные данные.")
            else:
                with st.spinner("Формируем черновик…"):
                    draft, source = draft_pilot(answers)
                st.session_state.pop("diagnostic-example", None)
                revision = task.get("revision", 0) + 1
                view.change(lambda doc: doc.update(task={
                    "answers": answers, "draft": draft, "source": source, "revision": revision,
                }), "Черновик готов к редактированию.")
    if not task.get("draft"):
        return
    st.subheader("Черновик технического задания")
    st.caption(task["source"])
    with st.form(f"customer-draft-{task['revision']}"):
        draft = {key: field(label, task["draft"][key], multiline=True) for key, label in DRAFT_FIELDS.items()}
        if st.form_submit_button("Сохранить черновик", type="primary"):
            if not all(draft[key] for key in DRAFT_FIELDS if key != "subtask"):
                st.error("Заполните все поля, кроме необязательной подзадачи для джуна.")
            else:
                def update(doc):
                    doc["task"]["draft"] = draft
                    doc["task"].pop("matches", None)
                    doc["task"].pop("filters", None)
                view.change(update, "Черновик сохранён. Теперь можно запустить подбор.")


def proposals(view):
    st.subheader("Подбор исполнителей")
    data = view.data
    task = data["task"]
    if not task.get("draft"):
        st.info("Сначала сформируйте черновик ТЗ в разделе «Задачи и ТЗ».")
        return
    filters = task.get("filters", {})
    frozen = bool(data["offers"])
    if not frozen:
        with st.form("match-filters"):
            required = st.multiselect("Обязательные навыки", list(SKILLS),
                                      default=filters.get("required", []))
            budget = st.number_input("Бюджет работ, ₽", 1, 1_000_000, filters.get("budget", 40000), step=1000)
            days = st.number_input("Максимальный срок, дней", 1, 365, filters.get("days", 7))
            if st.form_submit_button("Найти исполнителей", type="primary"):
                with st.spinner("Сравниваем задачу с профилями и кейсами…"):
                    matches, source = rank(data, required, budget, days)
                view.change(lambda doc: doc["task"].update(
                    matches=matches, match_source=source, filters={"required": required, "budget": budget, "days": days},
                ), "Подборка обновлена.")
    if "matches" not in task:
        return
    st.caption(f"{task['match_source']} · сходство задачи и кандидата с учётом релевантных подтверждений")
    if not task["matches"]:
        st.info("Подходящих кандидатов нет. Измените обязательные навыки, бюджет или срок.")
        return
    for offer in task["matches"]:
        candidate = offer["candidate"]
        with st.container(border=True, key=f"match-{candidate}"):
            st.subheader(offer["name"], anchor=False)
            st.text(f"{offer['level']} · {offer['role']}")
            st.caption("Отдельная подзадача" if offer["junior"] else "Основной объём пилота")
            st.text(f"{money(offer['budget'] * 100)} · {offer['days']} дн.")
            value("Подход", offer["approach"])
            if offer["required"]:
                value("Обязательные навыки", ", ".join(offer["required"]))
            if offer["evidence"]:
                with st.expander("Почему кандидат подходит", expanded=True):
                    evidence_list(offer["evidence"])
            else:
                st.caption("Совпадение по профилю. Подтверждённых релевантных кейсов пока нет.")
            if candidate in data["offers"]:
                st.caption("Приглашение отправлено")
            elif not data["pilot"] and st.button("Пригласить в закрытую заявку", key=f"invite-{candidate}",
                                                disabled=not verified(data, "customer", "organization")):
                view.change(lambda doc: invite(doc, candidate), "Приглашение отправлено.")
    if not verified(data, "customer", "organization"):
        st.info("Чтобы отправить приглашение, подтвердите компанию в разделе «Профиль».")


def invitations(view):
    data = view.data
    if not data["offers"]:
        st.info("Пригласите исполнителя из подборки, чтобы начать обсуждение.")
        return
    selected = st.selectbox("Приглашённый исполнитель", list(data["offers"]),
                            format_func=lambda key: data["offers"][key]["match"]["name"])
    offer = data["offers"][selected]
    st.caption({"accepted": "Исполнитель принял приглашение", "declined": "Исполнитель отклонил приглашение",
                "": "Ожидает ответа исполнителя"}[offer["reply"]])
    chat(view, selected, ("customer", "customer"))
    if not data["pilot"] and offer["reply"] == "accepted":
        if st.button("Согласовать пилот с этим исполнителем", type="primary"):
            view.change(lambda doc: open_pilot(doc, selected), "Сделка открыта. Условия можно сохранить в разделе «Пилот».")


def customer_workflow(view):
    profile = view.data["profiles"].get("customer")
    if not profile:
        registration(view)
        return
    st.title("Кабинет заказчика")
    st.text(profile["company"])
    section, tab = active_tab("customer-section", ["Профиль", "Задачи и ТЗ", "Подбор", "Приглашения", "Пилот"])
    with tab:
        if section == "Профиль":
            st.caption(profile["email"])
            verification_panel(view, "customer")
        elif section == "Задачи и ТЗ":
            task_editor(view)
        elif section == "Подбор":
            proposals(view)
        elif section == "Приглашения":
            invitations(view)
        else:
            trade(view, ("customer", "customer"))
