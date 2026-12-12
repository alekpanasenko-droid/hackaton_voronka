from pathlib import Path
import sqlite3

import psycopg
import streamlit as st

from pilot_config import setting
from pilot_storage import WorkspaceStore
from pilot_widgets import ROLE_NAMES, WorkspaceView, show_notice
from pilot_workflows import WORKFLOWS


ROOT = Path(__file__).parent
DIST = ROOT / "ui" / "dist"
st.set_page_config(page_title="Микропилот · ИТ-проекты Кубани", layout="wide")


@st.cache_resource
def storage(dsn, path):
    return WorkspaceStore(dsn, path)


def home():
    st.session_state.pop("open_workflow", None)


def select_role():
    st.session_state["open_workflow"] = st.session_state["workspace-role"]
    st.session_state["last_registration_role"] = st.session_state["workspace-role"]


def landing():
    component = st.components.v2.component(
        "micropilot_landing",
        html='<div class="pilot-root"></div>',
        css=(DIST / "landing.css").read_text(encoding="utf-8"),
        js=(DIST / "landing.js").read_text(encoding="utf-8"),
        isolate_styles=False,
    )
    result = component(
        key="micropilot_home",
        data={"lastRole": st.session_state.get("last_registration_role")},
        on_registration_change=lambda: None,
    )
    role = result.get("registration")
    if isinstance(role, str) and role in WORKFLOWS:
        st.session_state["open_workflow"] = role
        st.session_state["last_registration_role"] = role
        st.session_state.pop("workspace-role", None)
        st.rerun()


def workspace(active):
    st.html(DIST / "workspace.css")
    st.html(f'<span class="workspace-theme-{active}" hidden></span>')
    st.button("На главную", on_click=home)
    st.segmented_control("Роль в демо", list(ROLE_NAMES), format_func=ROLE_NAMES.__getitem__,
                         default=active, key="workspace-role", on_change=select_role,
                         label_visibility="collapsed", required=True)
    st.caption("Демо-пространство с вымышленными данными. Переключайте роли, чтобы пройти одну сделку с трёх сторон.")
    show_notice()

    store = storage(setting("MICROPILOT_DATABASE_URL"), setting("MICROPILOT_SQLITE_PATH", ".micropilot/demo.sqlite3"))
    code = st.session_state.get("workspace-code")
    snapshot = store.load(code) if code else None
    if not snapshot:
        code = store.create()
        st.session_state["workspace-code"] = code
        snapshot = store.load(code)

    with st.expander("Продолжить демо в другом окне"):
        st.caption("Код открывает доступ ко всей демо-заявке. Сохраните его для продолжения или передайте участникам демо.")
        st.code(code, language=None, wrap_lines=True)
        with st.form("resume-demo", clear_on_submit=True):
            entered = st.text_input("Код демо-пространства", max_chars=64, type="password").strip()
            if st.form_submit_button("Открыть по коду"):
                if not store.load(entered):
                    st.error("Демо-пространство не найдено. Проверьте код.")
                else:
                    st.session_state["workspace-code"] = entered
                    st.session_state.pop("diagnostic-example", None)
                    st.session_state.pop("sandbox-example", None)
                    st.session_state["notice"] = ("success", "Демо-пространство открыто.")
                    st.rerun()

    with st.container(key=f"cabinet-{code}"):
        WORKFLOWS[active](WorkspaceView(store, code, snapshot))


active = st.session_state.get("open_workflow")
if active in WORKFLOWS:
    try:
        workspace(active)
    except (sqlite3.Error, psycopg.Error):
        st.error("Хранилище временно недоступно. Обновите страницу через несколько секунд.")
else:
    landing()
