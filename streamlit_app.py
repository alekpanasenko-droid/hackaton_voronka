import sqlite3

import psycopg
import streamlit as st

from pilot_config import setting
from pilot_storage import WorkspaceStore
from pilot_widgets import WorkspaceView, render_interface, show_notice
from pilot_workflows import WORKFLOWS


st.set_page_config(page_title="Микропилот · ИТ-проекты Кубани", layout="wide")


@st.cache_resource
def storage(dsn, path):
    return WorkspaceStore(dsn, path)


def navigation(active):
    result = render_interface(
        key="micropilot_workspace" if active else "micropilot_home",
        data={"workspaceRole": active, "lastRole": st.session_state.get("last_registration_role")},
        on_navigation_change=lambda: None,
    )
    target = result.get("navigation")
    if target == "home" and active:
        st.session_state.pop("open_workflow", None)
        st.rerun()
    if isinstance(target, str) and target in WORKFLOWS and target != active:
        st.session_state["open_workflow"] = target
        st.session_state["last_registration_role"] = target
        st.rerun()


def resume_workspace(store, code):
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
                    st.session_state.pop("sandbox-example", None)
                    st.session_state["notice"] = ("success", "Демо-пространство открыто.")
                    st.rerun()


def workspace(active):
    show_notice()

    store = storage(setting("MICROPILOT_DATABASE_URL"), setting("MICROPILOT_SQLITE_PATH", ".micropilot/demo.sqlite3"))
    code = st.session_state.get("workspace-code")
    snapshot = store.load(code) if code else None
    if not snapshot:
        code = store.create()
        st.session_state["workspace-code"] = code
        snapshot = store.load(code)

    view = WorkspaceView(store, code, snapshot)
    resume_after = active == "customer" and bool(view.data["profiles"].get("customer"))
    if not resume_after:
        resume_workspace(store, code)
    with st.container(key=f"cabinet-{code}"):
        WORKFLOWS[active](view)
    if resume_after:
        resume_workspace(store, code)


active = st.session_state.get("open_workflow")
navigation(active)
if active in WORKFLOWS:
    with st.container(key="workspace-main"):
        try:
            workspace(active)
        except (sqlite3.Error, psycopg.Error):
            st.error("Хранилище временно недоступно. Обновите страницу через несколько секунд.")
