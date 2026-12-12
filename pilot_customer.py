import re
from base64 import b64decode

import streamlit as st

from pilot_ai import SKILLS, draft_pilot
from pilot_diagnostic import EXPENSE_FIELDS, advance, begin, missing_field, sample_conversation
from pilot_domain import (
    DEMO_COMPANY_INN, EGRUL_INVITATION_REQUIRED, EGRUL_UPLOAD_LIMIT_MB, company_extract, create_demo_customer,
    invitation_chat_closed_reason, invite, open_pilot, require_company_inn, submit_company_extract,
)
from pilot_market_ui import market_assessment
from pilot_matching import candidates, rank
from pilot_payments import money
from pilot_trade_ui import chat, trade
from pilot_widgets import MAX_TEXT, cabinet_link, cabinet_navigation, cabinet_page_key, candidate_portfolio, field, value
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
CUSTOMER_PAGES = (
    ("diagnostic", "AI-диагност"), ("profile", "Профиль"),
    ("invitations", "Приглашения"), ("pilots", "Пилоты"),
)
EXECUTORS_PAGE = ("executors", "Исполнители")
MAX_MATCH_BUDGET = 1_000_000


def registration(view):
    st.title("Регистрация заказчика")
    st.caption("Создайте демо-профиль или заполните данные своей компании.")
    if st.button("Создать демо-профиль компании", type="primary"):
        view.change(create_demo_customer, "Демо-профиль и учебная выписка сохранены. Можно отправлять приглашения.")
    with st.form("customer-registration"):
        company = field("Название компании")
        email = field("Рабочая почта", placeholder="team@example.com")
        inn = st.text_input("ИНН компании", max_chars=10).strip()
        pdf = st.file_uploader("Выписка из ЕГРЮЛ (необязательно)", type="pdf", max_upload_size=EGRUL_UPLOAD_LIMIT_MB)
        st.caption("Выписка нужна для отправки приглашений. Её можно загрузить сейчас или позже в профиле.")
        if st.form_submit_button("Создать профиль заказчика", type="primary"):
            if not company or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                st.error("Укажите название компании и почту в формате team@example.com.")
            else:
                def save(document):
                    require_company_inn(inn)
                    document["profiles"]["customer"] = {"company": company, "email": email, "inn": inn}
                    if pdf is not None:
                        submit_company_extract(document, inn, pdf.name, pdf.getvalue())

                view.change(save, "Профиль сохранён." if pdf is None else "Профиль и выписка сохранены.")


def company_verification(view):
    st.subheader("Подтверждение компании")
    extract = company_extract(view.data)
    if extract and extract.get("demo"):
        st.info("Учебная выписка добавлена. Приглашения доступны в демо.")
        st.text(f"Демо-ИНН {extract['inn']}")
        st.download_button("Скачать учебную выписку", b64decode(extract["pdf_base64"]),
                           file_name=extract["filename"], mime="application/pdf", on_click="ignore")
    elif extract:
        st.info("Выписка загружена. Аккаунт компании пока не подтверждён. В демо можно продолжить работу.")
        st.text(f"ИНН {extract['inn']} · {extract['filename']}")
    else:
        st.warning("Аккаунт компании не подтверждён. Укажите ИНН и загрузите выписку из ЕГРЮЛ.")
    st.caption("Для демо используйте тестовый PDF. Проверка сведений и полномочий представителя пока недоступна.")
    st.link_button("Получить выписку на сайте ФНС", "https://egrul.nalog.ru/")
    extract_revision = extract["submitted_at"] if extract else "new"
    inn_key = f"customer-egrul-inn-{view.code}-{extract_revision}"
    profile = view.data["profiles"]["customer"]
    st.session_state.setdefault(inn_key, extract["inn"] if extract else profile.get("inn", ""))
    st.button("Подставить демо-ИНН", on_click=st.session_state.__setitem__,
              args=(inn_key, DEMO_COMPANY_INN))
    with st.form("customer-egrul", clear_on_submit=True):
        inn = st.text_input("ИНН компании", key=inn_key, max_chars=10).strip()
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
    answers = diagnostic["answers"]
    with st.container(key="diagnostic-history", border=False, height=340, autoscroll=True):
        for message in messages:
            with st.chat_message(message["role"]):
                st.text(message["content"], width="stretch")
    if submitted := st.chat_input("Сообщение AI-диагносту", max_chars=MAX_TEXT, key="task-diagnostic-chat"):
        if message := submitted.strip():
            with st.spinner("Диагност отвечает…"):
                updated = advance(diagnostic, message, model)
            save_diagnostic(view, updated, create_draft=not task.get("draft") and missing_field(updated["answers"]) is None)
    with st.container(key="diagnostic-tools", horizontal=True, horizontal_alignment="distribute",
                      vertical_alignment="center"):
        st.caption(source)
        if not task.get("diagnostic") and not task.get("draft") and st.button("Подставить демо-пример задачи"):
            save_diagnostic(view, sample_conversation(EXAMPLE), create_draft=True)
        elif len(messages) > 1 and st.button("Начать новый диалог"):
            save_diagnostic(view, begin())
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
    st.title("AI-ДИАГНОСТ", anchor=False)
    data = view.data
    task = data["task"]
    if data["offers"]:
        st.caption("Черновик зафиксирован после отправки первого приглашения.")
        for key, label in DRAFT_FIELDS.items():
            if task["draft"][key]:
                value(label, task["draft"][key])
    else:
        diagnostic_chat(view, task)
        if not task.get("draft"):
            return
        st.subheader("Черновик технического задания")
        st.caption(task["source"])
        with st.form(f"customer-draft-{task['revision']}"):
            draft = {
                key: field(label, task["draft"][key], multiline=True,
                           height=180 if key in {"scope", "acceptance"} else 100)
                for key, label in DRAFT_FIELDS.items()
            }
            if st.form_submit_button("Сохранить черновик"):
                if not all(draft[key] for key in DRAFT_FIELDS if key != "subtask"):
                    st.error("Заполните все поля, кроме необязательной подзадачи для джуна.")
                else:
                    def update(doc):
                        doc["task"]["draft"] = draft
                        doc["task"].pop("matches", None)
                        doc["task"].pop("filters", None)
                    view.change(update, "Черновик сохранён.")
    cabinet_link(view, "customer", "executors", "Перейти к списку исполнителей", primary=True)
    market_assessment(view, task)


def save_matches(view, required, budget, days, description=None):
    with st.spinner("Сравниваем задачу с профилями и кейсами…"):
        matches, source = rank(view.data, required, budget, days)
    view.change(lambda doc: doc["task"].update(
        matches=matches, match_source=source, filters={"required": required, "budget": budget, "days": days},
    ), description)


def proposals(view):
    st.subheader("Исполнители")
    cabinet_link(view, "customer", "diagnostic", "Вернуться к ТЗ")
    data = view.data
    has_extract = bool(company_extract(data))
    if not has_extract:
        st.info(EGRUL_INVITATION_REQUIRED)
        cabinet_link(view, "customer", "profile", "Открыть профиль компании")
    task = data["task"]
    if not task.get("draft"):
        st.info("Сначала сформируйте черновик ТЗ в AI-диагносте.")
        return
    filters = task.get("filters", {})
    selected_budget = filters.get("budget", MAX_MATCH_BUDGET)
    frozen = bool(data["offers"])
    if not frozen and "matches" not in task:
        save_matches(view, filters.get("required", []), selected_budget, filters.get("days", 7))
        return
    if not frozen:
        with st.expander("Фильтры исполнителей"), st.form("match-filters"):
            required = st.multiselect("Обязательные навыки", list(SKILLS),
                                      default=filters.get("required", []))
            budget = st.number_input("Бюджет работ, ₽", 1, MAX_MATCH_BUDGET, selected_budget, step=1000)
            days = st.number_input("Максимальный срок, дней", 1, 365, filters.get("days", 7))
            if st.form_submit_button("Найти исполнителей", type="primary"):
                save_matches(view, required, budget, days, "Список исполнителей обновлён.")
    if "matches" not in task:
        return
    st.caption(f"{task['match_source']} · сходство задачи и кандидата с учётом релевантных подтверждений")
    if not task["matches"]:
        st.info("Подходящих кандидатов нет. Измените обязательные навыки, бюджет или срок.")
        return
    directory = candidates(data)
    for offer in task["matches"]:
        candidate = offer["candidate"]
        profile = directory.get(candidate, offer)
        with st.container(border=True, key=f"match-{candidate}"):
            st.subheader(offer["name"], anchor=False)
            st.text(f"{offer['level']} · {offer['role']}")
            st.caption("Отдельная подзадача" if offer["junior"] else "Основной объём пилота")
            st.text(f"{money(offer['budget'] * 100)} · {offer['days']} дн.")
            if not (fit := profile.get("business_fit")):
                scope = "отдельную часть задачи" if offer["junior"] else "основную работу по пилоту"
                fit = (
                    f"Готов взять {scope}. С похожими работами можно ознакомиться в профиле."
                    if offer["evidence"] else
                    f"Готов взять {scope} в указанный срок. Подтверждённых похожих работ пока нет."
                )
            value("Почему кандидат подходит", fit)
            with st.expander(f"Открыть профиль · {offer['name']}"):
                value("Что предлагает", offer["approach"])
                if skills := profile.get("skills", offer["required"]):
                    value("Навыки", ", ".join(skills))
                candidate_portfolio(profile, data.get("portfolio_projects", {}).get(candidate, []),
                                    key=f"portfolio-{view.code}-{candidate}")
            if candidate in data["offers"]:
                st.caption("Приглашение отправлено")
                if not invitation_chat_closed_reason(data, candidate):
                    st.button("Написать исполнителю", key=f"message-{candidate}",
                              on_click=open_invitation, args=(view, candidate))
            elif not data["pilot"] and st.button("Пригласить в закрытую заявку", key=f"invite-{candidate}",
                                                disabled=not has_extract):
                view.change(lambda doc: invite(doc, candidate), "Приглашение отправлено.")


def invitation_key(view):
    return f"customer-invitation-{view.code}"


def open_invitation(view, candidate):
    st.session_state[invitation_key(view)] = candidate
    st.session_state[cabinet_page_key(view, "customer")] = "invitations"


def invitations(view):
    data = view.data
    if not data["offers"]:
        st.info("Пригласите исполнителя из списка, чтобы начать обсуждение.")
        if data["task"].get("draft"):
            cabinet_link(view, "customer", "executors", "Перейти к списку исполнителей")
        return
    selected = st.selectbox("Приглашённый исполнитель", list(data["offers"]),
                            format_func=lambda key: data["offers"][key]["match"]["name"],
                            key=invitation_key(view))
    offer = data["offers"][selected]
    st.caption({"accepted": "Исполнитель принял приглашение", "declined": "Исполнитель отклонил приглашение",
                "": "Ожидает ответа исполнителя"}[offer["reply"]])
    chat(view, selected, ("customer", "customer"))
    if not data["pilot"] and offer["reply"] == "accepted":
        if st.button("Согласовать пилот с этим исполнителем", type="primary"):
            view.change(lambda doc: open_pilot(doc, selected), "Сделка открыта. Условия можно сохранить в разделе «Пилоты».")


def customer_workflow(view):
    profile = view.data["profiles"].get("customer")
    if not profile:
        registration(view)
        return
    section, content = cabinet_navigation(view, "customer", CUSTOMER_PAGES, "diagnostic",
                                          extra=(EXECUTORS_PAGE,))
    with content:
        if section == "diagnostic":
            with st.container(key="diagnostic-page"):
                task_editor(view)
            return
        st.title("Кабинет заказчика")
        st.text(profile["company"])
        if section == "profile":
            st.caption(profile["email"])
            company_verification(view)
            if view.data["task"].get("draft"):
                cabinet_link(view, "customer", "executors", "Перейти к списку исполнителей")
        elif section == "executors":
            proposals(view)
        elif section == "invitations":
            invitations(view)
        else:
            trade(view, ("customer", "customer"))
