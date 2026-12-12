import streamlit as st

from pilot_market import assess_market, market_subject
from pilot_payments import money


SOURCE_LABELS = {
    "case": "Кейс внедрения", "offer": "Прайс исполнителя",
    "tariff": "Тариф сервиса", "benchmark": "Обзор рынка",
}
PRICE_LABELS = {
    "implementation": "Разовая цена внедрения", "monthly": "Ежемесячная цена", "usage": "Цена за единицу",
}


@st.cache_data(ttl=600, max_entries=64, show_spinner=False)
def cached_assessment(subject):
    return assess_market(subject)


def save_assessment(view, subject, *, refresh=False):
    with st.spinner("Ищем похожие внедрения и проверяем опубликованные цены…", show_time=True):
        report = assess_market(subject) if refresh else cached_assessment(subject)
    view.change(lambda document: document["task"].update(market={"subject": subject, "report": report}))


def market_assessment(view, task):
    subject = market_subject(task["draft"])
    if not subject:
        return
    st.subheader("Рыночная оценка внедрения")
    saved = task.get("market") or {}
    if saved.get("subject") != subject:
        save_assessment(view, subject)
        return
    report = saved["report"]
    status = report["status"]
    if status != "done":
        messages = {
            "unconfigured": "Для веб-поиска нужны настройки Yandex AI Studio.",
            "unavailable": "Веб-поиск сейчас недоступен. Черновик ТЗ доступен для работы.",
            "no_sources": "В найденной выдаче не удалось подтвердить источники по этому решению.",
        }
        st.caption(messages[status])
    else:
        render_assessment(report, task.get("answers") or {})
    if st.button("Обновить рыночную оценку", key="market-refresh"):
        save_assessment(view, subject, refresh=True)


def render_assessment(report, answers):
    estimate = report["implementation"]
    if estimate:
        low = money(estimate["low"] * 100)
        high = estimate["high"]
        if high is None:
            price = f"от {low}"
        elif high == estimate["low"]:
            price = low
        else:
            price = f"{low} – {money(high * 100)}"
        st.metric("Ориентир на внедрение", price)
        basis = "Рыночные обзоры" if estimate["benchmark_only"] else "Кейсы и прайсы исполнителей"
        st.caption(f"Проверено {report['date']}. {basis} в расчёте — {estimate['count']}.")
    else:
        st.info("В найденных источниках нет подтверждённой цены на сопоставимое внедрение.")
        st.caption(f"Источники проверены {report['date']}.")

    st.markdown("#### Почему это выгодно проверять")
    if expense := answers.get("money_spent"):
        st.text(f"Текущие расходы по оценке заказчика — {expense}")
    st.text(report["reason"] or "Пилот позволит сравнить стоимость обработки одной операции до и после внедрения.")
    if report["validation"]:
        st.markdown("**Что замерить на пилоте**")
        st.text(report["validation"])

    included = set(estimate["urls"]) if estimate else set()
    with st.expander("Похожие внедрения и источники"):
        for row in report["sources"]:
            with st.container(border=True):
                st.text(row["title"])
                st.caption(SOURCE_LABELS[row["kind"]])
                if row["scope"]:
                    st.text(row["scope"])
                if row["confirmed_price"]:
                    st.caption(PRICE_LABELS[row["unit"]])
                    st.text(row["confirmed_price"])
                    if row["url"] in included:
                        st.caption("Использован при расчёте ориентира на внедрение.")
                else:
                    st.caption("Опубликованную цену подтвердить не удалось.")
                st.link_button("Открыть источник", row["url"])
