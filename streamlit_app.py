from pathlib import Path

import streamlit as st

from pilot_workflows import WORKFLOWS


DIST = Path(__file__).parent / "ui" / "dist"

st.set_page_config(page_title="Микропилот · ИТ-проекты Кубани", layout="wide")

landing = st.components.v2.component(
    "micropilot_landing",
    html='<div class="pilot-root"></div>',
    css=(DIST / "landing.css").read_text(encoding="utf-8"),
    js=(DIST / "landing.js").read_text(encoding="utf-8"),
    isolate_styles=False,
)


def close_workflow():
    st.session_state.pop("open_workflow", None)


def register(workflow):
    st.caption("Демонстрационный сценарий. Используйте вымышленные данные.")
    workflow()


result = landing(
    key="micropilot_home",
    data={"lastRole": st.session_state.get("last_registration_role")},
    on_registration_change=lambda: None,
)
role = result.get("registration")
if isinstance(role, str) and role in WORKFLOWS:
    st.session_state.open_workflow = role
    st.session_state.last_registration_role = role

if active := st.session_state.get("open_workflow"):
    title, workflow = WORKFLOWS[active]
    open_dialog = st.dialog(title, width="medium", on_dismiss=close_workflow)
    open_dialog(register)(workflow)
