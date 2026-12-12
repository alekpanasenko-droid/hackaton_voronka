import streamlit as st

from pilot_domain import (
    STAGES, accept_work, agree_terms, assign_work, post_message, refund, release, request_revision,
    reserve, review_work, save_terms, submit_work,
)
from pilot_matching import candidates
from pilot_payments import DEFAULT_MENTOR_PERCENT, estimate, money
from pilot_sandbox import PRACTICE, REVIEW_ITEMS, sample_csv
from pilot_widgets import ROLE_NAMES, field, render_interface, valid_url, value


DEMO_SAMPLE = sample_csv(PRACTICE).strip()
DEMO_RESULT = {
    "contribution": "Проверила 5 переходов и зафиксировала ошибки для строк 102 и 104.",
    "metrics": "5 переходов, 2 ошибки, доля ошибок 40% на согласованной тестовой выборке.",
    "material": "Строка 102: HTTP 404. Строка 104: HTTP 503. Проверка: сравнить коды ответа в приложенной CSV.",
}


def chat(view, candidate, actor):
    offer = view.data["offers"][candidate]
    pilot = view.data["pilot"]
    accepted = offer["reply"] == "accepted"
    if not accepted and not offer["messages"]:
        return
    active = accepted and (not pilot or pilot["candidate"] == candidate)
    if active:
        label = "Открыть чат с исполнителем" if actor[0] == "customer" else "Открыть чат с заказчиком"
    else:
        label = "История переписки"
    with st.expander(label):
        st.caption("Сообщения видны участникам приглашения в этом демо-пространстве.")
        for message in offer["messages"]:
            with st.chat_message("user" if message["role"] == "customer" else "assistant",
                                 avatar=":material/person:"):
                st.caption(ROLE_NAMES[message["role"]])
                st.text(message["body"])
        if active:
            with st.form(f"chat-{actor[0]}-{candidate}", clear_on_submit=True):
                message = field("Сообщение", multiline=True)
                if st.form_submit_button("Отправить"):
                    view.change(lambda data: post_message(data, candidate, actor, message), "Сообщение отправлено.")


def edit_terms(view, pilot):
    mentor = view.data["profiles"].get("mentor", {})
    if not mentor:
        st.info("Создайте профиль наставника и подтвердите его руководящий опыт, чтобы зафиксировать условия.")
    else:
        st.text(f"За проверку отвечает {mentor['name']}")
    terms = pilot["terms"] or pilot["proposal"]
    use_example = (pilot["candidate"] == "demo-qa" and terms["sample"] ==
                   "Обезличенные события кликов и ответы сервера для 20 тестовых переходов.")
    default_csv = DEMO_SAMPLE if use_example else ""
    sample_description = "5 вымышленных переходов с идентификатором и кодом HTTP." if use_example else terms["sample"]
    if default_csv:
        st.caption("В демо для тестировщика подставлена короткая CSV. Уточните описание выборки перед согласованием.")
    with st.form("pilot-terms"):
        updated = {
            "scope": field("Объём работ", terms["scope"], multiline=True),
            "baseline": field("Исходная метрика", terms["baseline"], multiline=True),
            "sample": field("Описание тестовой выборки", sample_description, multiline=True),
            "sample_csv": field("Данные выборки CSV для песочницы (необязательно)",
                                terms.get("sample_csv", default_csv), multiline=True),
            "acceptance": field("Критерии приёмки", terms["acceptance"], multiline=True),
            "days": st.number_input("Срок, дней", 1, 365, terms["days"]),
            "budget": st.number_input("Бюджет работ, ₽", 1, 1_000_000, terms["budget"], step=1000),
            "mentor_percent": st.number_input("Доля наставника, % от бюджета работ", 0, 100,
                                              terms.get("mentor_percent", DEFAULT_MENTOR_PERCENT)),
        }
        if st.form_submit_button("Сохранить и согласовать условия", type="primary"):
            view.change(lambda data: save_terms(data, updated), "Условия заказчика зафиксированы.")


def payment_breakdown(terms):
    payment = estimate(terms["budget"], terms["mentor_percent"])
    parts = [
        ("Исполнителю", payment["contractor"], "contractor"),
        (f"Наставнику ({terms['mentor_percent']}%)", payment["mentor"], "mentor"),
        ("Комиссия платформы", payment["fee"], "fee"),
    ]
    render_interface(key="pilot-payment", data={"payment": {
        "budget": money(terms["budget"] * 100),
        "reserved": money(payment["reserved"]),
        "parts": [
            {"label": label, "value": money(amount), "share": amount / payment["reserved"], "id": part}
            for label, amount, part in parts
        ],
    }})


def agreement(view, pilot, actor):
    role, _ = actor
    if role == "customer":
        with st.expander("Условия пилота", expanded=not pilot["terms"]):
            edit_terms(view, pilot)
    elif not pilot["terms"]:
        st.info("Дождитесь, пока заказчик сохранит объём работ, выборку и бюджет.")
    if not pilot["terms"]:
        return
    for party, label in ROLE_NAMES.items():
        st.text(f"{label} · {'Условия согласованы' if party in pilot['agreed'] else 'Ожидает согласования'}")
    if role != "customer" and role not in pilot["agreed"]:
        if st.button("Подтвердить условия пилота", type="primary"):
            view.change(lambda data: agree_terms(data, actor), "Условия согласованы.")
    if role == "customer" and len(pilot["agreed"]) == 3:
        if st.button("Резервировать оплату в демо", type="primary"):
            view.change(reserve, "Демо-оплата зарезервирована.")


def team_assignment(view, pilot):
    candidate = pilot["candidate"]
    profile = candidates(view.data)[candidate]
    assignment = pilot.get("assignment", {})
    with st.form("pilot-assignment"):
        options = [skill for skill in profile["skills"] if profile["level"] != "Джун" or any(
            item["verified"] and skill in item["skills"] for item in profile["evidence"]
        )]
        skill = st.selectbox("Навык исполнителя", options,
                             index=options.index(assignment["skill"]) if assignment.get("skill") in options else 0)
        scope = field("Назначение исполнителю", assignment.get("scope", pilot["terms"]["scope"]), multiline=True)
        if st.form_submit_button("Назначить подзадачу", type="primary"):
            view.change(lambda data: assign_work(data, candidate, skill, scope), "Задача назначена исполнителю.")


def sandbox(view, pilot, actor):
    role, candidate = actor
    if role == "mentor":
        team_assignment(view, pilot)
        return
    if role != "contractor":
        return
    offer = view.data["offers"][candidate]
    if offer["match"]["junior"] and not pilot.get("assignment"):
        st.info("Наставник должен назначить подзадачу, прежде чем её можно сдать.")
        return
    st.subheader("Сдача в песочнице")
    is_example = pilot["terms"]["sample_csv"].strip() == DEMO_SAMPLE
    if is_example and st.button("Подставить результат по демо-выборке"):
        st.session_state["sandbox-example"] = len(pilot["submissions"])
        st.rerun()
    defaults = DEMO_RESULT if is_example and st.session_state.get("sandbox-example") == len(pilot["submissions"]) else {}
    with st.form(f"sandbox-{candidate}-{len(pilot['submissions'])}-{bool(defaults)}"):
        result = {
            "contribution": field("Личный вклад", defaults.get("contribution", ""), multiline=True),
            "metrics": field("Фактические показатели", defaults.get("metrics", ""), multiline=True),
            "material": field("Результат и шаги для проверки", defaults.get("material", ""), multiline=True),
            "url": field("Ссылка на демо или отчёт (необязательно)", placeholder="https://"),
        }
        if st.form_submit_button("Сдать результат наставнику", type="primary"):
            if result["url"] and not valid_url(result["url"]):
                st.error("Для ссылки на результат используйте HTTPS.")
            else:
                view.change(lambda data: submit_work(data, candidate, result), "Результат передан наставнику.")


def revision_action(view, role, count):
    with st.form(f"pilot-revision-{role}-{count}", clear_on_submit=True):
        reason = field("Что нужно доработать", multiline=True)
        if st.form_submit_button("Отправить на доработку"):
            view.change(lambda data: request_revision(data, role, reason), "Результат отправлен на доработку.")


def review(view, pilot):
    count = len(pilot["submissions"])
    st.subheader("Проверка по чек-листу")
    with st.form(f"pilot-review-{count}"):
        checks = [label for label in REVIEW_ITEMS if st.checkbox(label)]
        note = field("Что проверили и какой результат получили", multiline=True)
        if st.form_submit_button("Передать заказчику", type="primary"):
            view.change(lambda data: review_work(data, checks, note), "Проверка сохранена. Заказчик может принять работу.")
    with st.expander("Запросить доработку"):
        revision_action(view, "mentor", count)


def submission_history(pilot):
    for index, result in reversed(list(enumerate(pilot["submissions"], start=1))):
        with st.expander(f"Результат сдачи {index}", expanded=index == len(pilot["submissions"])):
            value("Личный вклад", result["contribution"])
            value("Фактические показатели", result["metrics"])
            value("Материал для проверки", result["material"])
            if result["url"]:
                st.link_button("Открыть результат", result["url"])
            if "review" in result:
                value("Заключение наставника", result["review"]["note"])
                for check in result["review"]["checks"]:
                    st.text(check)
            if "revision" in result:
                value("Причина доработки", result["revision"]["reason"])


def trade(view, actor):
    role, identity = actor
    pilot = view.data["pilot"]
    st.subheader("Микропилот")
    if not pilot or (role == "contractor" and identity != pilot["candidate"]):
        st.info("Сделка появится после согласия исполнителя и выбора его заказчиком.")
        return
    offer = view.data["offers"][pilot["candidate"]]
    st.text(f"{offer['match']['name']} · {offer['match']['level']}")
    status = pilot["status"]
    render_interface(key="pilot-status", data={"deal": {
        "status": status, "label": STAGES[status],
        "history": [event["status"] for event in pilot["history"]],
    }})
    if terms := pilot["terms"]:
        with st.expander("Согласованные параметры", expanded=status == "agreement" and role != "customer"):
            value("Объём работ", terms["scope"])
            value("Исходная метрика", terms["baseline"])
            value("Выборка", terms["sample"])
            value("Критерии приёмки", terms["acceptance"])
            st.text(f"Срок · {terms['days']} дн.")
            st.text(f"Проверяющий наставник · {terms['mentor']}")
            if terms["sample_csv"]:
                st.download_button("Скачать тестовую выборку CSV", terms["sample_csv"],
                                   "pilot-sample.csv", "text/csv", on_click="ignore")
        payment_breakdown(terms)
    if assignment := pilot.get("assignment"):
        with st.expander("Назначенная подзадача"):
            value(assignment["skill"], assignment["scope"])

    if pilot["submissions"]:
        submission_history(pilot)
    if status == "agreement":
        agreement(view, pilot, actor)
    elif status in {"reserved", "revision"}:
        sandbox(view, pilot, actor)
        if role == "customer":
            with st.expander("Вернуть демо-резерв"):
                with st.form("pilot-refund"):
                    reason = field("Причина возврата", multiline=True)
                    if st.form_submit_button("Оформить возврат"):
                        view.change(lambda data: refund(data, reason), "Демо-резерв возвращён заказчику.")
    elif status == "submitted" and role == "mentor":
        review(view, pilot)
    elif status == "reviewed" and role == "customer":
        if st.button("Принять работу", type="primary"):
            view.change(accept_work, "Работа принята. Подтверждённый демо-кейс добавлен в профиль исполнителя.")
        with st.expander("Запросить доработку"):
            revision_action(view, role, len(pilot["submissions"]))
    elif status == "accepted" and role == "customer":
        if st.button("Распределить демо-выплату", type="primary"):
            view.change(release, "Демо-выплата распределена.")
    elif status == "refunded":
        st.text(f"Возвращено заказчику · {money(pilot['settlement']['refunded'])}")
        st.text(pilot["settlement"]["reason"])

    with st.expander("История сделки"):
        for event in pilot["history"]:
            st.text(STAGES[event["status"]])
