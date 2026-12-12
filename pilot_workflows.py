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
TEAM_MEMBERS = [
    ("Анна · младший аналитик", "Аналитика событий и метрик"),
    ("Илья · младший разработчик", "Диагностика и исправление переходов"),
    ("Лера · младший тестировщик", "Проверка сценариев и отчёт об ошибках"),
]
MENTOR_TASKS = [
    "Сверить события переходов",
    "Воспроизвести и исправить ошибку",
    "Проверить сценарии и оформить отчёт",
]


def demo_status(role, status):
    st.html(f'<p class="pilot-demo-status" data-role="{role}" role="status">{status}</p>')


def show_value(label, value):
    st.markdown(f"**{label}**")
    st.text(value)


def metric_row(items):
    columns = st.columns(len(items))
    for column, (label, value, help_text) in zip(columns, items):
        with column:
            with st.container(border=True):
                st.metric(label, value, help=help_text)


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
    st.info("Это демонстрационная регистрация. Используйте вымышленные данные.")
    st.button("Заполнить демо-примером", on_click=fill_customer_example)
    with st.form("customer_registration"):
        company = st.text_input("Название компании", key="customer_company")
        email = st.text_input("Рабочая почта", placeholder="team@example.com", key="customer_email")
        problem = st.text_area("Описание проблемы", placeholder=EXAMPLE_PROBLEM, key="customer_problem")
        if not st.form_submit_button("Создать кабинет компании", type="primary"):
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


def customer_draft_editor(profile):
    st.subheader("Черновик технического задания")
    st.caption("Шаблонный демонстрационный черновик — ИИ-генерация здесь не подключена.")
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


def customer_workflow():
    profile = st.session_state.get("customer_profile")
    if not profile:
        profile = customer_form()
        if profile:
            st.rerun()
        return

    st.title("Личный кабинет заказчика")
    st.caption("Задачи, технические черновики и подбор исполнителей для компании.")
    demo_status("customer", "Демо-профиль · проверка компании не подключена")
    saved_draft = st.session_state.get("saved_pilot_draft")
    metric_row([
        ("Профиль компании", "Создан", "Данные доступны только в текущей демонстрационной сессии."),
        ("Активная задача", "1", "Отображается пример задачи из вашей регистрации."),
        ("Черновик ТЗ", "Сохранён" if saved_draft else "Готов к правке", "Черновик составлен по шаблону, не ИИ-моделью."),
    ])

    overview_tab, tasks_tab, matches_tab = st.tabs(["Обзор", "Задачи и ТЗ", "Исполнители и сделки"])
    with overview_tab:
        st.subheader("Текущий запрос компании")
        with st.container(border=True):
            st.caption("Проблема на языке бизнеса")
            st.text(profile["problem"])
            st.caption(f"Контакт для демонстрации: {profile['email']}")
        st.markdown("#### Следующий шаг")
        st.info("Уточните метрику и критерий приёмки в черновике ТЗ, затем обсудите состав пилота с исполнителем.")
        st.caption("Верификация компании и внутренние переговоры пока не подключены.")

    with tasks_tab:
        st.subheader("Что важно уточнить по задаче")
        st.caption("Пример вопросов, которые могут помочь перевести бизнес-проблему в измеримую задачу.")
        st.markdown(
            "1. На каком переходе теряются пользователи и какую страницу открывают?\n"
            "2. За какой период получена исходная цифра?\n"
            "3. Какие данные доступны: веб-аналитика, события или серверные логи?"
        )
        customer_draft_editor(profile)

    with matches_tab:
        st.subheader("Подходящие исполнители")
        st.caption("Примеры карточек для демонстрации. Реальный поиск и ранжирование не подключены.")
        candidate_columns = st.columns(2)
        candidates = [
            (
                "Специалист по тестированию",
                "Проверка ключевых переходов и оформление списка воспроизводимых ошибок.",
                "Навыки: тестирование · аналитика событий",
            ),
            (
                "Наставник и команда джунов",
                "Команда может разделить диагностику, исправление и проверку результата.",
                "Роли: аналитик · разработчик · тестировщик",
            ),
        ]
        for column, (title, explanation, skills) in zip(candidate_columns, candidates):
            with column, st.container(border=True):
                st.markdown(f"#### {title}")
                st.caption(skills)
                st.write(explanation)
                st.button("Перейти к исполнителю", disabled=True, key=f"customer_match_{title}")
        st.warning("Внутренний чат, проверка исполнителей и договор через эскроу в прототипе не работают.")


def contractor_form():
    st.info("Демо-форма исполнителя. Не указывайте реальные персональные или конфиденциальные данные.")
    name = st.text_input("ФИО", key="contractor_name")
    role = st.text_input("Рабочая роль", placeholder="Например, тестировщик", key="contractor_role")
    stack = st.text_input("Стек", placeholder="Например, Python, pytest, SQL", key="contractor_stack")
    work_format = st.selectbox("Формат работы", ["Самостоятельно", "Как ИП", TEAM_FORMAT], key="work_format")
    team = st.text_input("К какой команде присоединиться", key="contractor_team") if work_format == TEAM_FORMAT else ""
    if not st.button("Создать кабинет исполнителя", type="primary"):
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
    st.subheader("Портфолио и пет-проект")
    st.caption("Для демо подойдёт публичный репозиторий и тестовый файл. Не загружайте закрытый код или документы с персональными данными.")
    saved = st.session_state.get("saved_pet_project", {})
    github = st.text_input("Ссылка на GitHub (обязательно)", saved.get("url", ""), placeholder="https://github.com/account/repository", key="pet_github")
    uploaded = st.file_uploader(
        "Материал проекта (необязательно)",
        type=["zip", "pdf", "png", "jpg", "jpeg"],
        key="pet_project_file",
        max_upload_size=10,
        help="Загруженный файл хранится только в памяти текущей демонстрационной сессии.",
    )
    st.button("Подставить демо-описание", on_click=fill_pet_description)
    description = st.text_area("Описание проекта", saved.get("description", ""), key="pet_description")
    st.caption("Автоматическое описание проекта с помощью ИИ пока не подключено.")
    if st.button("Сохранить пет-проект"):
        if not valid_github_url(github.strip()):
            st.error("Для сохранения укажите HTTPS-ссылку на репозиторий GitHub.")
        else:
            st.session_state.saved_pet_project = {
                "url": github.strip(),
                "description": description.strip(),
                "file_name": uploaded.name if uploaded else saved.get("file_name", ""),
            }
            st.success("Пет-проект сохранён в профиле этой демонстрационной сессии.")
    saved = st.session_state.get("saved_pet_project", {})
    if saved:
        with st.container(border=True):
            st.markdown("**Сохранённый пет-проект**")
            if saved.get("description"):
                st.text(saved["description"])
            if saved.get("file_name"):
                st.caption(f"Материал: {saved['file_name']}")
            st.link_button("Открыть репозиторий пет-проекта", saved["url"])


def skills_test():
    st.subheader("Входная проверка навыков")
    st.caption("Демонстрационный вопрос по диагностике пользовательских переходов.")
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
        demo_status("contractor" if passed else "", "Навык подтверждён в демо" if passed else "Ответ нужно повторить")
        st.caption(
            "По событиям и ответам сервера можно локализовать переход с потерями."
            if passed else "Начните с данных о переходе и ответа сервера. Вы можете ответить ещё раз."
        )


def contractor_experience():
    st.subheader("Подтверждение опыта")
    methods = [
        "Документ о стаже (в прототипе не загружать)",
        "Контакт рекомендателя",
        "Внешний рейтинг фриланс-площадки",
        "Обезличенный кейс команды",
        "Документы ИП (в прототипе не загружать)",
    ]
    chosen = st.selectbox("Как вы хотите подтвердить опыт?", methods, key="contractor_evidence_method")
    if st.button("Добавить способ подтверждения", key="save_contractor_evidence"):
        st.session_state.contractor_evidence_method_saved = chosen
        st.success("Способ подтверждения отмечен в кабинете.")
    st.caption(
        "Проверка документов и контактов не подключена. Не загружайте трудовую книжку, удостоверения, "
        "контактные данные третьих лиц или другие реальные чувствительные сведения."
    )
    if saved := st.session_state.get("contractor_evidence_method_saved"):
        st.info(f"Выбранный способ: {saved}")


def contractor_workflow():
    profile = st.session_state.get("contractor_profile")
    if not profile:
        profile = contractor_form()
        if profile:
            st.rerun()
        return

    skill_state = st.session_state.get("skill_passed")
    skill_label = "Подтверждён в демо" if skill_state is True else "Можно пройти" if skill_state is None else "Нужно повторить"
    saved_project = st.session_state.get("saved_pet_project", {})
    st.title("Личный кабинет исполнителя")
    st.caption("Профиль, портфолио, проверка навыков и подходящие форматы работы.")
    demo_status("contractor", "Демо-профиль · проверка опыта не подключена")
    metric_row([
        ("Навык", skill_label, "Результат только демонстрационного теста."),
        ("Пет-проекты", "1" if saved_project else "0", "Проект сохраняется только в текущей сессии."),
        ("Формат работы", "Команда" if profile["format"] == TEAM_FORMAT else profile["format"], "Фриланс, ИП или присоединение к команде."),
    ])

    overview_tab, projects_tab, skills_tab = st.tabs(["Обзор", "Портфолио и проекты", "Навыки и опыт"])
    with overview_tab:
        st.subheader(f"Здравствуйте, {profile['name']}")
        with st.container(border=True):
            show_value("Рабочая роль и стек", f"{profile['role']} · {profile['stack']}")
            show_value("Формат", f"{profile['format']} · {profile['team']}" if profile["team"] else profile["format"])
        st.markdown("#### Возможности для исполнителя")
        opportunity_columns = st.columns(2)
        with opportunity_columns[0], st.container(border=True):
            st.markdown("##### Небольшие задачи")
            st.write("Демо-карточки задач для независимых специалистов и ИП.")
        with opportunity_columns[1], st.container(border=True):
            st.markdown("##### Работа в команде")
            st.write("В командном формате можно подключаться к задачам под руководством наставника.")
        st.caption("Реальные заявки, рейтинг и отклики пока не подключены.")

    with projects_tab:
        pet_project()
        st.divider()
        st.subheader("Демонстрационная задача")
        with st.container(border=True):
            st.markdown("**Проверить пользовательские переходы**")
            st.write("Результат: список проверенных сценариев и воспроизводимых ошибок.")
            st.caption("Предложение условное — отклики и договоры не работают в демо.")

    with skills_tab:
        skills_test()
        st.divider()
        contractor_experience()


def mentor_form():
    st.info("Демо-регистрация наставника. Используйте вымышленные данные.")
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
        if not st.form_submit_button("Создать кабинет наставника", type="primary"):
            return None

    name, specialization, role = (value.strip() for value in (name, specialization, role))
    if not name or not specialization or not role or not evidence:
        st.error("Заполните ФИО, специализацию, руководящую роль и выберите способ подтверждения.")
        return None

    profile = {"name": name, "specialization": specialization, "role": role, "evidence": evidence}
    st.session_state.mentor_profile = profile
    return profile


def mentor_team():
    st.subheader("Команда джунов")
    st.caption("Все участники и кейс ниже вымышлены и приведены для демонстрации кабинета.")
    for member, responsibility in TEAM_MEMBERS:
        with st.container(border=True):
            columns = st.columns([1, 2])
            columns[0].markdown(f"**{member}**")
            columns[1].write(responsibility)

    assignments = st.session_state.setdefault("mentor_assignments", [])
    st.subheader("Распределить задачу")
    with st.form("mentor_assignment_form"):
        assignee = st.selectbox("Участник", [member for member, _ in TEAM_MEMBERS])
        task = st.selectbox("Задача", MENTOR_TASKS)
        if st.form_submit_button("Назначить в демо-плане", type="primary"):
            assignments.append({"assignee": assignee, "task": task})
            st.session_state.mentor_assignments = assignments
            st.success("Задача назначена в демо-плане.")
    if assignments:
        st.markdown("#### Текущий план")
        for assignment in assignments:
            st.write(f"- **{assignment['assignee']}** — {assignment['task']}")
    else:
        st.caption("Пока нет назначенных задач.")


def mentor_workflow():
    profile = st.session_state.get("mentor_profile")
    if not profile:
        profile = mentor_form()
        if profile:
            st.rerun()
        return

    assignments = st.session_state.get("mentor_assignments", [])
    st.title("Личный кабинет наставника")
    st.caption("Команда, распределение задач, проверка качества и условия пилота.")
    demo_status("mentor", "Демо-профиль · подтверждение опыта не подключено")
    metric_row([
        ("Участники команды", str(len(TEAM_MEMBERS)), "Состав демонстрационный."),
        ("Задачи распределены", str(len(assignments)), "Назначения хранятся только в текущей сессии."),
        ("Вознаграждение", "Согласовать", "Финансовые расчёты и договоры не подключены."),
    ])

    overview_tab, team_tab, profile_tab = st.tabs(["Обзор", "Команда и задачи", "Профиль наставника"])
    with overview_tab:
        st.subheader(f"Здравствуйте, {profile['name']}")
        st.write(f"**Роль:** {profile['role']} · **Специализация:** {profile['specialization']}")
        st.markdown("#### Этапы пилота")
        stage_columns = st.columns(3)
        for column, label, detail in zip(
            stage_columns,
            ["Постановка", "Работа команды", "Проверка результата"],
            ["Уточнить критерии", "Распределить задачи", "Провести ревью перед сдачей"],
        ):
            with column, st.container(border=True):
                st.markdown(f"**{label}**")
                st.caption(detail)
        st.info("Наставник распределяет работу по навыкам участников и проверяет результат до передачи заказчику.")

    with team_tab:
        mentor_team()
        st.divider()
        st.subheader("Контроль качества")
        review_items = [
            "Исходная метрика согласована",
            "Работа команды прошла ревью",
            "Результат проверен на согласованной выборке",
        ]
        for item in review_items:
            st.checkbox(item, key=f"mentor_review_{item}")
        st.caption("Отметки являются частью демонстрационной сессии и не подтверждают приёмку реальной работы.")

    with profile_tab:
        show_value("Руководящая роль и специализация", f"{profile['role']} · {profile['specialization']}")
        show_value("Выбранный способ подтверждения", profile["evidence"])
        st.info("Подтверждение опыта тимлида/сеньора, договор с компанией и расчёт вознаграждения пока не подключены.")
        st.caption("В демо не загружайте трудовые документы или реальные персональные данные.")


WORKFLOWS = {
    "customer": ("Кабинет заказчика", customer_workflow),
    "contractor": ("Кабинет исполнителя", contractor_workflow),
    "mentor": ("Кабинет наставника", mentor_workflow),
}
