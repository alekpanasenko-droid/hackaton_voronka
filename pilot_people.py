import streamlit as st

from pilot_ai import SKILLS, describe_project
from pilot_catalog import CATALOG, MENTOR, MENTOR_EVIDENCE, QA
from pilot_config import RATING
from pilot_domain import respond, update_team, verified_experience
from pilot_matching import candidates, evidence_rating
from pilot_payments import money
from pilot_sandbox import PRACTICE, grade_sample, new_holdout, sample_csv
from pilot_trade_ui import chat, trade
from pilot_widgets import (
    add_evidence, cabinet_navigation, edit_profile, evidence_list, field, valid_url, value, verification_panel,
)


FORMATS = ["Самостоятельно", "Как ИП", "В составе команды"]
LEVELS = ["Джун", "Специалист", "Команда"]
CONTRACTOR_PAGES = (
    ("invitations", "Приглашения"), ("profile", "Профиль"), ("portfolio", "Портфолио"),
    ("skills", "Навыки и опыт"), ("pilots", "Пилоты"),
)
MENTOR_PAGES = (
    ("experience", "Руководящий опыт"), ("profile", "Профиль"),
    ("team", "Команда"), ("pilots", "Пилоты"),
)


def contractor_registration(view):
    st.caption("Выберите формат работы и навыки, по которым хотите получать приглашения.")
    if st.button("Создать демо-профиль подрядчика", type="primary"):
        edit_profile(view, "contractor", {
            "name": "Алексей Орлов", "role": "Тестировщик", "stack": "Python, pytest, SQL",
            "format": FORMATS[0], "team": "", "skills": [QA], "level": LEVELS[0],
            "approach": "Проверю работу на контрольной выборке и опишу шаги воспроизведения ошибок.",
            "budget": 12000, "days": 3,
        })
    with st.form("contractor-profile"):
        name = field("Имя или название команды")
        role = field("Рабочая роль", placeholder="Тестировщик")
        stack = field("Стек", placeholder="Python, pytest, SQL")
        work_format = st.selectbox("Формат работы", FORMATS)
        team = field("Название команды (для участников команды)")
        level = st.selectbox("Уровень", LEVELS)
        skills = st.multiselect("Навыки для подбора", list(SKILLS))
        approach = field("Что вы готовы делать в пилоте", multiline=True)
        budget = st.number_input("Стоимость предложения, ₽", 1, 1_000_000, 12000, step=1000)
        days = st.number_input("Типовой срок, дней", 1, 365, 3)
        if st.form_submit_button("Создать профиль исполнителя", type="primary"):
            if not all((name, role, stack, skills, approach)) or (work_format == FORMATS[2] and not team):
                st.error("Укажите имя, роль, стек, навыки и подход. Для работы в команде укажите её название.")
            else:
                edit_profile(view, "contractor", {
                    "name": name, "role": role, "stack": stack, "format": work_format,
                    "team": team if work_format == FORMATS[2] else "", "skills": skills, "level": level,
                    "approach": approach, "budget": budget, "days": days,
                })


def pet_project(view):
    st.subheader("Пет-проект")
    st.caption("Добавьте ссылку на GitHub и опишите материалы, из которых нужно составить карточку.")
    profile = view.data["profiles"]["contractor"]
    saved = profile.get("pet", {})
    with st.form("pet-material"):
        github = field("Репозиторий GitHub", saved.get("url", ""), placeholder="https://github.com/account/repository")
        demo = field("Ссылка на демо или материалы", saved.get("demo", ""), placeholder="https://")
        materials = field("Материалы проекта", saved.get("materials", ""), multiline=True,
                          placeholder="Фрагмент README, выполненная работа и использованный стек")
        if st.form_submit_button("Предложить описание и теги", type="primary"):
            if not valid_url(github, github=True) or (demo and not valid_url(demo)) or not materials:
                st.error("Укажите HTTPS-ссылку на репозиторий GitHub и добавьте текст о проекте.")
            else:
                inputs = {"url": github, "demo": demo, "materials": materials}
                with st.spinner("Готовим описание по вашим материалам…"):
                    draft, source = describe_project(inputs)
                revision = profile.get("pet_draft", {}).get("revision", 0) + 1
                view.change(lambda doc: doc["profiles"]["contractor"].update(
                    pet_draft={**inputs, **draft, "source": source, "revision": revision},
                ), "Описание готово к редактированию.")
    if draft := profile.get("pet_draft"):
        st.caption(draft["source"])
        with st.form(f"pet-description-{draft['revision']}"):
            description = field("Описание", draft["description"], multiline=True)
            tags = field("Технологии", draft["tags"], multiline=True)
            areas = field("Области работы", draft["areas"], multiline=True)
            if st.form_submit_button("Сохранить пет-проект"):
                if not description:
                    st.error("Добавьте описание проекта.")
                else:
                    project = {**draft, "description": description, "tags": tags, "areas": areas}
                    view.change(lambda doc: doc["profiles"]["contractor"].update(pet=project), "Пет-проект сохранён.")
    if saved:
        with st.container(border=True):
            value("Описание проекта", saved["description"])
            if saved["tags"]:
                value("Технологии", saved["tags"])
            if saved["areas"]:
                value("Области работы", saved["areas"])
            st.link_button("Открыть GitHub", saved["url"])
            if saved["demo"]:
                st.link_button("Открыть материалы проекта", saved["demo"])


def portfolio_projects(view, identity):
    st.subheader("Добавленные проекты")
    projects = view.data.get("portfolio_projects", {}).get(identity, [])
    with st.expander("Добавить проект"):
        source = st.radio("Способ добавления", ["По ссылке", "Вручную"], horizontal=True,
                          key=f"portfolio-source-{identity}")
        external = source == "По ссылке"
        with st.form(f"portfolio-project-{identity}-{len(projects)}"):
            title = field("Название проекта")
            url = ""
            if external:
                url = st.text_input("Ссылка на проект", placeholder="https://", max_chars=2048).strip()
            description = field(
                "Описание (необязательно)" if external else "Описание проекта",
                multiline=True,
                placeholder="Какая была задача, что вы сделали и какой результат получили",
            )
            if st.form_submit_button("Сохранить проект", type="primary"):
                if not title:
                    st.error("Укажите название проекта.")
                elif external and not valid_url(url):
                    st.error("Введите полную ссылку на проект, начиная с https://.")
                elif not external and not description:
                    st.error("Опишите проект и свой вклад.")
                else:
                    project = {"title": title, "description": description, "url": url}
                    view.change(
                        lambda data: data.setdefault("portfolio_projects", {}).setdefault(identity, []).append(project),
                        "Проект добавлен в портфолио.",
                    )
    for project in reversed(projects):
        with st.container(border=True):
            st.text(project["title"], width="stretch")
            if project["description"]:
                st.text(project["description"], width="stretch")
            if project["url"]:
                st.link_button("Открыть проект на платформе", project["url"])


def practical_test(view):
    st.subheader("Практическая проверка")
    st.write("По кодам ответа найдите все ошибочные переходы (400 и выше) и вычислите их долю.")
    test = view.data["skill_tests"].get("contractor", {})
    if test.get("summary"):
        st.info(test["summary"])
    if test.get("passed"):
        st.success("Тестирование · навык подтверждён в демо.")
        return
    with st.expander("Тренировочный пример"):
        st.code(sample_csv(PRACTICE), language=None)
        st.text("Ошибочные строки 102 и 104 · 2 из 5, то есть 40%.")
    if not test:
        if st.button("Получить контрольную выборку", type="primary"):
            view.change(lambda data: data["skill_tests"].update(contractor={"sample": new_holdout()}),
                        "Контрольная выборка готова.")
        return
    st.download_button("Скачать контрольную выборку CSV", sample_csv(test["sample"]),
                       "skills-check.csv", "text/csv", on_click="ignore")
    with st.form("contractor-practical-test"):
        submitted_ids = field("ID ошибочных строк через запятую")
        percent = st.number_input("Доля ошибок, %", 0.0, 100.0, step=1.0, format="%.1f")
        if st.form_submit_button("Проверить результат", type="primary"):
            graded = grade_sample(test["sample"], submitted_ids, percent)

            def save(doc):
                doc["skill_tests"]["contractor"].update(graded)
                if graded["passed"]:
                    current = doc["verification"].get("contractor", {}).get("experience", {})
                    if not current:
                        verified_experience(doc, "contractor", "Демо-проверка навыка")
            view.change(save, "Проверка завершена.")


def contractor_invitations(view, identity):
    offer = view.data["offers"].get(identity)
    if not offer:
        st.info("У этого профиля пока нет приглашений в закрытые заявки.")
        return
    st.subheader("Приглашение в закрытую заявку")
    task = view.data["task"]["draft"]
    match = offer["match"]
    value("Предлагаемая работа", task["subtask"] if match["junior"] else task["scope"])
    st.text(f"{money(match['budget'] * 100)} · {match['days']} дн.")
    if not view.data["pilot"]:
        reply = offer["reply"]
        if reply != "accepted" and st.button("Принять приглашение", type="primary"):
            view.change(lambda doc: respond(doc, identity, "accepted"), "Приглашение принято.")
        if reply != "declined" and st.button("Отклонить приглашение"):
            view.change(lambda doc: respond(doc, identity, "declined"), "Приглашение отклонено.")
        if reply:
            st.caption("Приглашение принято" if reply == "accepted" else "Приглашение отклонено")
    chat(view, identity, ("contractor", identity))


def contractor_workflow(view):
    heading = st.container()
    available = ["contractor", *CATALOG]
    directory = candidates(view.data)
    incoming = view.data["offers"]
    default = view.data["pilot"].get("candidate") or next(iter(incoming), "contractor")
    identity = st.selectbox("Профиль исполнителя в демо", available, index=available.index(default),
                            format_func=lambda key: "Свой профиль" if key == "contractor" else (
                                f"{directory[key]['name']} · {directory[key]['level']}"
                            ))
    if identity not in directory:
        heading.title("Регистрация подрядчика")
        contractor_registration(view)
        return
    heading.title("Кабинет подрядчика")
    profile = directory[identity]
    section, content = cabinet_navigation(view, "contractor", CONTRACTOR_PAGES, "invitations")
    with content:
        st.text(f"{profile['name']} · {profile['level']}")
        if section == "profile":
            value("Роль и навыки", f"{profile['role']} · {', '.join(profile['skills'])}")
            if identity == "contractor":
                value("Стек", profile["stack"])
                value("Формат работы", " · ".join(filter(None, (profile["format"], profile["team"]))))
                verification_panel(view, "contractor")
            else:
                st.caption("Вымышленный исполнитель из демокаталога с результатами входной проверки или ревью.")
        elif section == "portfolio":
            portfolio_projects(view, identity)
            if identity == "contractor":
                pet_project(view)
            st.subheader("Коммерческие кейсы")
            if cases := view.data["cases"].get(identity):
                evidence_list(cases)
            else:
                st.caption("Подтверждённый демо-кейс появится после приёмки оплачиваемой работы в демо.")
        elif section == "skills":
            if identity == "contractor":
                if profile["level"] == "Джун":
                    practical_test(view)
                add_evidence(view, "contractor", ["Публичный кейс", "Обезличенный кейс", "Рекомендация", "Внешний рейтинг"],
                             profile["skills"])
            st.subheader("Источники и рейтинг")
            st.text(f"{RATING.label} · {evidence_rating(profile['evidence'])} / {RATING.maximum}")
            st.caption("Баллы дают пройденные тесты, кейсы после ревью и результаты принятых пилотов.")
            evidence_list(profile["evidence"])
        elif section == "invitations":
            contractor_invitations(view, identity)
        else:
            trade(view, ("contractor", identity))


def mentor_registration(view):
    if st.button("Создать демо-профиль наставника", type="primary"):
        edit_profile(view, "mentor", MENTOR)
    with st.form("mentor-profile"):
        name = field("Имя")
        specialization = field("Специализация")
        role = field("Руководящая роль")
        if st.form_submit_button("Создать кабинет наставника"):
            if not all((name, role, specialization)):
                st.error("Укажите имя, специализацию и руководящую роль.")
            else:
                edit_profile(view, "mentor", {"name": name, "role": role, "specialization": specialization})


def mentor_evidence(view):
    evidence = view.data["evidence"].get("mentor", [])
    if not any(item["verified"] for item in evidence):
        with st.expander("Проверить руководящий опыт в демо"):
            st.caption("Сценарий воспроизводит результат ревью вымышленного случая.")
            value(MENTOR_EVIDENCE["title"], MENTOR_EVIDENCE["detail"])
            if st.button("Подтвердить руководящий опыт в демо"):
                def save(doc):
                    doc["evidence"].setdefault("mentor", []).append(MENTOR_EVIDENCE)
                    verified_experience(doc, "mentor", MENTOR_EVIDENCE["source"])
                view.change(save, "Руководящий опыт подтверждён по демо-рекомендации.")
    evidence_list(evidence)
    add_evidence(view, "mentor", ["Рекомендация", "Обезличенный кейс", "Внешний профиль"], [])


def mentor_team(view):
    st.subheader("Команда джунов")
    directory = candidates(view.data)
    members = view.data["team"]
    options = [
        key for key, profile in directory.items()
        if profile["level"] == "Джун" and key not in members and any(item["verified"] for item in profile["evidence"])
    ]
    if members:
        for member in members:
            value(directory[member]["name"], ", ".join(directory[member]["skills"]))
    else:
        st.caption("Добавьте участников по навыкам или назначьте подзадачу выбранному заказчиком джуну в пилоте.")
    if options:
        with st.form("mentor-team-members"):
            chosen = st.selectbox("Кандидат в команду", options, format_func=lambda key: (
                f"{directory[key]['name']} · {', '.join(directory[key]['skills'])}"
            ))
            if st.form_submit_button("Добавить в команду"):
                view.change(lambda doc: update_team(doc, chosen), "Участник добавлен в команду.")


def mentor_workflow(view):
    profile = view.data["profiles"].get("mentor")
    if not profile:
        st.title("Регистрация наставника")
        mentor_registration(view)
        return
    section, content = cabinet_navigation(view, "mentor", MENTOR_PAGES, "experience")
    with content:
        st.title("Кабинет наставника")
        st.text(f"{profile['name']} · {profile['role']}")
        if section == "profile":
            value("Специализация", profile["specialization"])
            verification_panel(view, "mentor")
        elif section == "experience":
            st.subheader("Руководящий опыт")
            mentor_evidence(view)
        elif section == "team":
            mentor_team(view)
        else:
            trade(view, ("mentor", "mentor"))
