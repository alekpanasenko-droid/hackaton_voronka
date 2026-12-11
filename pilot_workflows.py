import re
from urllib.parse import urlsplit

import streamlit as st


EXAMPLE_PROBLEM = "Теряем 15% пользователей при переходе на сайт"
NEEDS_DETAIL = "Требует уточнения"
TEAM_FORMAT = "В составе команды"
PET_EXAMPLE = (
    "Демо-проект проверяет, открываются ли страницы из списка ссылок, "
    "и составляет отчёт с кодами ответов и примерами ошибок."
)


def demo_status(role, status):
    st.html(f'<p class="pilot-demo-status" data-role="{role}" role="status">{status}</p>')


def show_value(label, value):
    st.markdown(f"**{label}**")
    st.text(value)


def valid_email(value):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value))


def valid_github_url(value):
    try:
        url = urlsplit(value)
    except ValueError:
        return False
    return (
        url.scheme == "https"
        and url.netloc.lower() in {"github.com", "www.github.com"}
        and bool(re.fullmatch(r"/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?", url.path))
        and all(part not in {".", ".."} for part in url.path.strip("/").split("/"))
    )


def fill_customer_example():
    st.session_state.customer_company = "Кубань Онлайн (демо)"
    st.session_state.customer_email = "team@example.com"
    st.session_state.customer_problem = EXAMPLE_PROBLEM


def customer_form():
    st.button("Заполнить демо-примером", on_click=fill_customer_example)
    with st.form("customer_registration"):
        company = st.text_input("Название компании", key="customer_company")
        email = st.text_input("Рабочая почта", placeholder="team@example.com", key="customer_email")
        problem = st.text_area("Описание проблемы", placeholder=EXAMPLE_PROBLEM, key="customer_problem")
        if not st.form_submit_button("Зарегистрировать компанию", type="primary"):
            return None

    company, email, problem = (value.strip() for value in (company, email, problem))
    if not company or not problem:
        st.error("Укажите название компании и опишите проблему.")
    elif not valid_email(email):
        st.error("Введите рабочую почту в формате name@example.com.")
    else:
        registration = {"company": company, "email": email, "problem": problem}
        st.session_state.customer_profile = registration
        return registration
    return None


def customer_draft(profile):
    is_example = profile["problem"].casefold().rstrip(".") == EXAMPLE_PROBLEM.casefold()
    goal = (
        "Найти этап, на котором теряются пользователи, и согласовать целевую долю успешных переходов."
        if is_example else "Согласовать измеримый результат пилота по описанной проблеме."
    )
    return {
        "Цель": f"{goal}\nЦелевое значение: {NEEDS_DETAIL}.",
        "Данные": (
            f"Переход и период наблюдения: {NEEDS_DETAIL}.\n"
            f"Доступные источники данных: {NEEDS_DETAIL}."
            if is_example else f"Источники, период и исходная метрика: {NEEDS_DETAIL}."
        ),
        "Критерий приёмки": f"Сравнить результат с согласованным исходным значением. Порог, выборка и период проверки: {NEEDS_DETAIL}.",
    }


def customer_workflow():
    profile = st.session_state.get("customer_profile") or customer_form()
    if not profile:
        return

    demo_status("customer", "Компания на проверке")
    show_value("Компания", profile["company"])
    show_value("Описание проблемы", profile["problem"])
    st.subheader("Что уточнит ИИ")
    st.caption(f"Пример обращения: «{EXAMPLE_PROBLEM}».")
    st.markdown(
        "1. На каком переходе происходит потеря: откуда приходят пользователи и какую страницу открывают?\n"
        "2. За какой период получена цифра 15%?\n"
        "3. Какие данные доступны: веб-аналитика, журнал событий или серверные логи?"
    )
    st.subheader("Редактируемый черновик ТЗ")
    draft = st.session_state.get("saved_pilot_draft") or customer_draft(profile)
    with st.form("pilot_draft_form"):
        updated = {
            label: st.text_area(label, value, key=f"draft_{index}", height=100)
            for index, (label, value) in enumerate(draft.items())
        }
        if st.form_submit_button("Сохранить черновик", type="primary"):
            st.session_state.saved_pilot_draft = {
                label: value.strip() or f"{NEEDS_DETAIL}." for label, value in updated.items()
            }
            st.success("Черновик сохранён в этой сессии.")


def contractor_form():
    name = st.text_input("ФИО", key="contractor_name")
    role = st.text_input("Рабочая роль", placeholder="Например, тестировщик", key="contractor_role")
    stack = st.text_input("Стек", placeholder="Например, Python, pytest, SQL", key="contractor_stack")
    work_format = st.selectbox("Формат работы", ["Самостоятельно", "Как ИП", TEAM_FORMAT], key="work_format")
    team = st.text_input("К какой команде присоединиться", key="contractor_team") if work_format == TEAM_FORMAT else ""
    if not st.button("Зарегистрироваться как подрядчик", type="primary"):
        return None

    name, role, stack, team = (value.strip() for value in (name, role, stack, team))
    if not name or not role or not stack or (work_format == TEAM_FORMAT and not team):
        st.error("Заполните ФИО, рабочую роль и стек. Для работы в команде укажите её название.")
        return None

    profile = {"name": name, "role": role, "stack": stack, "format": work_format, "team": team}
    st.session_state.contractor_profile = profile
    return profile


def fill_pet_description():
    st.session_state.pet_description = PET_EXAMPLE


def pet_project():
    st.subheader("Пет-проект")
    saved = st.session_state.get("saved_pet_project", {})
    github = st.text_input("Ссылка на GitHub", saved.get("url", ""), placeholder="https://github.com/account/repository", key="pet_github")
    st.button("Подставить демо-описание", on_click=fill_pet_description)
    description = st.text_area("Описание пет-проекта", saved.get("description", ""), key="pet_description")
    if st.button("Сохранить пет-проект"):
        if not valid_github_url(github.strip()):
            st.error("Для сохранения укажите HTTPS-ссылку на репозиторий GitHub.")
        else:
            saved = {"url": github.strip(), "description": description.strip()}
            st.session_state.saved_pet_project = saved
            st.success("Пет-проект сохранён в профиле этой сессии.")
    if saved:
        with st.container(border=True):
            if saved["description"]:
                st.text(saved["description"])
            st.link_button("Открыть репозиторий пет-проекта", saved["url"])


def skills_test():
    st.subheader("Навыки")
    st.caption("Демонстрационная входная проверка: диагностика переходов.")
    with st.form("demo_skill_test"):
        answer = st.radio(
            "После перехода часть пользователей не видит страницу. С чего начать проверку?",
            [
                "Увеличить бюджет на рекламу",
                "Сверить события перехода с ответами сервера",
                "Изменить дизайн главной страницы",
            ],
            index=None,
        )
        if st.form_submit_button("Проверить ответ", type="primary"):
            if answer is None:
                st.error("Выберите один вариант ответа.")
            else:
                st.session_state.skill_passed = answer == "Сверить события перехода с ответами сервера"
    if "skill_passed" in st.session_state:
        passed = st.session_state.skill_passed
        demo_status("contractor" if passed else "", "Навык подтверждён" if passed else "Требуется повторная проверка")
        st.caption(
            "По событиям и ответам сервера можно локализовать переход с потерями."
            if passed else "Начните с данных о переходе и ответа сервера. Вы можете ответить ещё раз."
        )


def contractor_workflow():
    profile = st.session_state.get("contractor_profile") or contractor_form()
    if not profile:
        return

    st.subheader("Профиль подрядчика")
    st.text(profile["name"])
    show_value("Рабочая роль и стек", f"{profile['role']} · {profile['stack']}")
    show_value("Формат работы", f"{profile['format']} · {profile['team']}" if profile["team"] else profile["format"])
    pet_project()
    skills_test()
    st.subheader("Опыт работы")
    st.markdown(
        "Варианты подтверждения опыта:\n\n"
        "- Документ о стаже\n"
        "- Рекомендация\n"
        "- Внешний рейтинг\n"
        "- Обезличенный кейс команды"
    )


def mentor_form():
    with st.form("mentor_registration"):
        name = st.text_input("ФИО", key="mentor_name")
        specialization = st.text_input("Специализация", key="mentor_specialization")
        role = st.text_input("Последняя руководящая роль", key="mentor_role")
        evidence = st.selectbox(
            "Способ подтверждения опыта",
            ["Рекомендация", "Обезличенный кейс команды", "Внешний профиль с опытом руководства"],
            index=None,
            placeholder="Выберите способ",
        )
        if not st.form_submit_button("Зарегистрироваться как наставник", type="primary"):
            return None

    name, specialization, role = (value.strip() for value in (name, specialization, role))
    if not name or not specialization or not role or not evidence:
        st.error("Заполните ФИО, специализацию, руководящую роль и выберите способ подтверждения.")
        return None

    profile = {"name": name, "specialization": specialization, "role": role, "evidence": evidence}
    st.session_state.mentor_profile = profile
    return profile


def mentor_workflow():
    profile = st.session_state.get("mentor_profile") or mentor_form()
    if not profile:
        return

    demo_status("mentor", "Опыт на проверке")
    st.text(profile["name"])
    show_value("Руководящая роль и специализация", f"{profile['role']} · {profile['specialization']}")
    show_value("Способ подтверждения", profile["evidence"])
    st.subheader("Демонстрационная команда")
    st.caption("Вымышленные участники пилота по диагностике переходов на сайт.")
    st.markdown(
        "- **Анна, младший аналитик** — сверяет события переходов и фиксирует исходное значение.\n"
        "- **Илья, младший разработчик** — воспроизводит ошибки и исправляет проблемные переходы.\n"
        "- **Лера, младший тестировщик** — проверяет сценарии на согласованной выборке."
    )
    st.markdown("**Наставник** проверяет измерения, код и результаты тестирования перед сдачей, отвечает за результат команды.")
    st.info("Вознаграждение за постановку задач, ревью и проверку результата согласуется до старта пилота.")


WORKFLOWS = {
    "customer": ("Регистрация заказчика", customer_workflow),
    "contractor": ("Регистрация подрядчика", contractor_workflow),
    "mentor": ("Регистрация наставника", mentor_workflow),
}
