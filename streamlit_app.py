from pathlib import Path

import streamlit as st

from pilot_workflows import WORKFLOWS


DIST = Path(__file__).parent / "ui" / "dist"

st.set_page_config(page_title="Микропилот · ИТ-проекты Кубани", layout="wide")


def return_to_landing():
    st.session_state.pop("open_workflow", None)


def register(workflow):
    st.caption("Демонстрационный сценарий. Используйте вымышленные данные.")
    workflow()


active = st.session_state.get("open_workflow")
if active in WORKFLOWS:
    title, workflow = WORKFLOWS[active]
    st.button("← На главную", on_click=return_to_landing, key="return_to_landing")
    st.divider()
    st.subheader(title)
    register(workflow)
else:
    landing = st.components.v2.component(
        "micropilot_landing",
        html='<div class="pilot-root"></div>',
        css=(DIST / "landing.css").read_text(encoding="utf-8"),
        js=(DIST / "landing.js").read_text(encoding="utf-8"),
        isolate_styles=False,
    )

    result = landing(
        key="micropilot_home",
        data={"lastRole": st.session_state.get("last_registration_role")},
        on_registration_change=lambda: None,
    )
    role = result.get("registration")
    if isinstance(role, str) and role in WORKFLOWS:
        st.session_state.open_workflow = role
        st.session_state.last_registration_role = role
        st.rerun()
