import re
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from pilot_domain import PilotError, verified, verify
from pilot_esia import OUTCOME_LABELS, ORGANIZATION_FORMATS, VERIFICATION_LABELS
from pilot_storage import StaleWorkspace


ROLE_NAMES = {"customer": "Заказчик", "contractor": "Подрядчик", "mentor": "Наставник"}
MAX_LINE = 160
MAX_TEXT = 2500
INTERFACE_DIST = Path(__file__).parent / "ui" / "dist"

render_interface = st.components.v2.component(
    "micropilot_interface",
    html='<div class="pilot-root"></div>',
    css=(INTERFACE_DIST / "landing.css").read_text(encoding="utf-8"),
    js=(INTERFACE_DIST / "landing.js").read_text(encoding="utf-8"),
    isolate_styles=False,
)


class WorkspaceView:
    def __init__(self, store, code, snapshot):
        self.store = store
        self.code = code
        self.version, self.data = snapshot

    def change(self, action, description=None):
        try:
            action(self.data)
            self.store.save(self.code, self.version, self.data)
        except PilotError as error:
            st.error(str(error))
            return
        except StaleWorkspace:
            st.session_state["notice"] = (
                "warning", "Данные изменились в другом окне. Проверьте обновлённое состояние и повторите действие."
            )
        else:
            if description:
                st.session_state["notice"] = ("success", description)
        st.rerun()


def cabinet_page_key(view, role):
    return f"cabinet-page-{view.code}-{role}"


def cabinet_navigation(view, role, links, default, *, extra=()):
    state_key = cabinet_page_key(view, role)
    pages = {key for key, _ in (*links, *extra)}
    current = st.session_state.get(state_key)
    if current not in pages:
        current = default
    with st.container(key="cabinet-layout"):
        sidebar, content = st.columns([1, 3], gap="medium")
        with sidebar:
            result = render_interface(
                key=f"cabinet-menu-{view.code}-{role}",
                data={"cabinet": {"role": role, "links": links, "current": current}},
                on_navigation_change=lambda: None,
            )
            target = result.get("navigation")
            if isinstance(target, str) and target in dict(links) and target != current:
                st.session_state[state_key] = target
                st.rerun()
    return current, content


def cabinet_link(view, role, page, label, *, primary=False):
    st.button(label, key=f"cabinet-link-{role}-{page}-{label}",
              type="primary" if primary else "secondary",
              on_click=st.session_state.__setitem__, args=(cabinet_page_key(view, role), page))


def show_notice():
    if notice := st.session_state.pop("notice", None):
        kind, message = notice
        getattr(st, kind)(message)


def valid_url(value, *, github=False):
    try:
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username or url.password or re.search(r"\s", value):
            return False
    except ValueError:
        return False
    if not github:
        return True
    return url.netloc.lower() in {"github.com", "www.github.com"} and bool(
        re.fullmatch(r"/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?", url.path)
    ) and all(part not in {".", ".."} for part in url.path.strip("/").split("/"))


def field(label, value="", *, key=None, multiline=False, placeholder=None, height=100):
    if multiline:
        return st.text_area(label, value=value, key=key, height=height, max_chars=MAX_TEXT, placeholder=placeholder).strip()
    return st.text_input(label, value=value, key=key, max_chars=MAX_LINE, placeholder=placeholder).strip()


def value(label, content):
    st.markdown(f"**{label}**")
    st.text(content)


def evidence_list(evidence):
    for item in evidence:
        with st.container(border=True):
            st.text(item["title"])
            st.caption(item["source"] + (" · Подтверждено в демо" if item["verified"] else " · Ожидает проверки"))
            if item.get("detail"):
                st.text(item["detail"])
            if item.get("url"):
                st.link_button("Открыть источник", item["url"])


def verification_panel(view, role):
    st.subheader("Подтверждения")
    document = view.data
    verification = document["verification"].get(role, {})
    profile = document["profiles"][role]
    for key, label in VERIFICATION_LABELS.items():
        item = verification.get(key, {})
        organization_field = key in {"organization", "authority"}
        if verified(document, role, key):
            status = f"{'Подтверждён в демо' if key == 'experience' else 'Демо-верификация'} · {item['source']}"
        elif organization_field and role != "customer" and profile.get("format") not in ORGANIZATION_FORMATS:
            status = "Не требуется для этого профиля"
        else:
            status = "Ожидает подтверждения"
        st.text(f"{label} · {status}")
    if verification.get("attempt") in {"cancelled", "unavailable"}:
        st.warning(OUTCOME_LABELS[verification["attempt"]])
    with st.expander("Подтвердить через Госуслуги", expanded=False):
        st.caption("Демо Госуслуг с вымышленными данными. Выберите результат, который хотите проверить.")
        with st.form(f"esia-{role}"):
            outcome = st.radio("Ответ сервиса", list(OUTCOME_LABELS), format_func=OUTCOME_LABELS.__getitem__)
            if st.form_submit_button("Применить деморезультат", type="primary"):
                view.change(lambda data: verify(data, role, outcome), OUTCOME_LABELS[outcome])


def edit_profile(view, role, profile):
    view.change(lambda data: data["profiles"].update({role: profile}), "Профиль сохранён.")


def add_evidence(view, role, options, skills):
    st.subheader("Добавить источник опыта")
    with st.form(f"evidence-{role}", clear_on_submit=True):
        source = st.selectbox("Вид подтверждения", options)
        title = field("Название")
        detail = field("Личный вклад и результат", multiline=True)
        url = field("Публичная ссылка на источник", placeholder="https://")
        if st.form_submit_button("Сохранить источник"):
            if not title or not detail or (url and not valid_url(url)):
                st.error("Укажите название и результат. Для ссылки используйте HTTPS.")
            elif not url and source in {"Внешний рейтинг", "Публичный кейс", "Внешний профиль"}:
                st.error("Для этого источника укажите публичную ссылку.")
            else:
                item = {"source": source, "title": title, "detail": detail, "url": url,
                        "skills": skills, "verified": False}
                view.change(lambda data: data["evidence"].setdefault(role, []).append(item), "Источник добавлен.")
