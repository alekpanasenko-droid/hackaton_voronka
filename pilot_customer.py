import re

import streamlit as st

from pilot_ai import SKILLS, draft_pilot
from pilot_diagnostic import EXPENSE_FIELDS, advance, begin, missing_field, sample_conversation
from pilot_domain import (
    EGRUL_INVITATION_REQUIRED, EGRUL_UPLOAD_LIMIT_MB, company_extract, invite, open_pilot,
    submit_company_extract,
)
from pilot_market_ui import market_assessment
from pilot_matching import rank
from pilot_payments import money
from pilot_trade_ui import chat, trade
from pilot_widgets import MAX_TEXT, active_tab, edit_profile, evidence_list, field, value
from pilot_yandex import DiagnosticModel, LOCAL_LABEL


EXAMPLE = {
    "problem": "Теряем 15% пользователей при переходе из каталога на сайт партнёра.",
    "process": "Пользователь нажимает кнопку в каталоге и переходит по ссылке на сайт партнёра.",
    "baseline": "15% переходов заканчиваются без открытия страницы за последние 14 дней.",
    "time_spent": "около 6 часов в неделю",
    "money_spent": "около 5 000 ₽ в неделю",
    "goal": "Сократить долю переходов без открытия страницы до 5% за 14 дней.",
    "data": "Обезличенные события кликов и ответы сервера для 20 тестовых переходов.",
    "independent": True,
}

DRAFT_FIELDS = {
    "scope": "Объём работ", "baseline": "Исходная метрика", "goal": "Желаемый результат",
    "data": "Доступные данные и выборка", "acceptance": "Критерии приёмки", "subtask": "Подзадача для джуна",
}


def registration(view):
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


def company_verification(view):
    st.subheader("Подтверждение компании")
    extract = company_extract(view.data)
    if extract:
        st.info("Выписка загружена. Аккаунт компании пока не подтверждён. В демо можно продолжить работу.")
        st.text(f"ИНН {extract['inn']} · {extract['filename']}")
    else:
        st.warning("Аккаунт компании не подтверждён. Укажите ИНН и загрузите выписку из ЕГРЮЛ.")
    st.caption("Для демо используйте тестовый PDF. Проверка сведений и полномочий представителя пока недоступна.")
    st.link_button("Получить выписку на сайте ФНС", "https://egrul.nalog.ru/")
    with st.form("customer-egrul", clear_on_submit=True):
        inn = st.text_input("ИНН компании", value=extract["inn"] if extract else "", max_chars=10).strip()
        pdf = st.file_uploader("Выписка из ЕГРЮЛ", type="pdf", max_upload_size=EGRUL_UPLOAD_LIMIT_MB)
        if st.form_submit_button("Заменить выписку" if extract else "Загрузить выписку", type="primary"):
            if pdf is None:
                st.error("Выберите PDF-файл с выпиской.")
            else:
                view.change(lambda doc: submit_company_extract(doc, inn, pdf.name, pdf.getvalue()),
                            "Выписка сохранена.")


def save_diagnostic(view, diagnostic, *, create_draft=False):
    def save(doc):
        task = doc["task"]
        task["diagnostic"] = diagnostic
        if create_draft:
            answers = diagnostic["answers"]
            suggestions = diagnostic.get("suggestions", {})
            task.update(
                answers=answers.copy(), draft=draft_pilot(answers, suggestions), draft_suggestions=suggestions.copy(),
                source=diagnostic["source"] or LOCAL_LABEL, revision=task.get("revision", 0) + 1,
            )
            for key in ("matches", "filters", "match_source"):
                task.pop(key, None)

    view.change(save, "Черновик готов к редактированию." if create_draft else None)


def diagnostic_chat(view, task):
    model = DiagnosticModel()
    diagnostic = task.get("diagnostic") or begin(task.get("answers"))
    messages = diagnostic["messages"]
    if model.configured:
        source = model.fallback_label if diagnostic["source"] == model.fallback_label else model.label
    else:
        source = LOCAL_LABEL
    st.caption(source)

    if not task.get("diagnostic") and not task.get("draft") and st.button("Подставить демо-пример задачи"):
        save_diagnostic(view, sample_conversation(EXAMPLE), create_draft=True)
    elif len(messages) > 1 and st.button("Начать новый диалог"):
        save_diagnostic(view, begin())

    answers = diagnostic["answers"]
    with st.container(border=True, height=340 if len(messages) > 4 else "content", autoscroll=True):
        for message in messages:
            with st.chat_message(message["role"]):
                st.text(message["content"], width="stretch")
    if submitted := st.chat_input("Сообщение AI-диагносту", max_chars=MAX_TEXT, key="task-diagnostic-chat"):
        if message := submitted.strip():
            with st.spinner("Диагност отвечает…"):
                updated = advance(diagnostic, message, model)
            save_diagnostic(view, updated, create_draft=not task.get("draft") and missing_field(updated["answers"]) is None)
    if not answers.get("problem"):
        return
    if task.get("answers") == answers and task.get("draft_suggestions", {}) == diagnostic.get("suggestions", {}):
        return
    has_draft = bool(task.get("draft"))
    if has_draft:
        action = "Обновить черновик по диалогу"
    elif missing_field(answers) == "costs":
        action = "Сформировать черновик без полной оценки"
    else:
        action = "Сформировать черновик ТЗ"
    if st.button(action, type="secondary" if has_draft else "primary"):
        completed = {field: "" for field in EXPENSE_FIELDS} | answers
        save_diagnostic(view, {**diagnostic, "answers": completed}, create_draft=True)


def task_editor(view):
    st.subheader("AI-диагност")
    data = view.data
    task = data["task"]
    if data["offers"]:
        st.caption("Черновик зафиксирован после отправки первого приглашения.")
        for key, label in DRAFT_FIELDS.items():
            if task["draft"][key]:
                value(label, task["draft"][key])
        market_assessment(view, task)
        return
    diagnostic_chat(view, task)
    if not task.get("draft"):
        return
    st.subheader("Черновик технического задания")
    st.caption(task["source"])
    with st.form(f"customer-draft-{task['revision']}"):
        draft = {
            key: field(label, task["draft"][key], multiline=True, height=180 if key in {"scope", "acceptance"} else 100)
            for key, label in DRAFT_FIELDS.items()
        }
        if st.form_submit_button("Сохранить черновик", type="primary"):
            if not all(draft[key] for key in DRAFT_FIELDS if key != "subtask"):
                st.error("Заполните все поля, кроме необязательной подзадачи для джуна.")
            else:
                def update(doc):
                    doc["task"]["draft"] = draft
                    doc["task"].pop("matches", None)
                    doc["task"].pop("filters", None)
                view.change(update, "Черновик сохранён. Теперь можно запустить подбор.")
    market_assessment(view, task)


def proposals(view):
    st.subheader("Подбор исполнителей")
    data = view.data
    has_extract = bool(company_extract(data))
    if not has_extract:
        st.info(EGRUL_INVITATION_REQUIRED)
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
                                                disabled=not has_extract):
                view.change(lambda doc: invite(doc, candidate), "Приглашение отправлено.")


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
            company_verification(view)
        elif section == "Задачи и ТЗ":
            task_editor(view)
        elif section == "Подбор":
            proposals(view)
        elif section == "Приглашения":
            invitations(view)
        else:
            trade(view, ("customer", "customer"))
