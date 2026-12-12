from pathlib import Path
import json
import unittest
from unittest.mock import patch
from uuid import uuid4

from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest
from postgres_fixture import isolated_dsn

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def emit(app, event, value):
    component = app.get("bidi_component")[0].proto
    states = WidgetStates()
    states.widgets.add(
        id=_make_trigger_id(component.id, "events"),
        json_trigger_value=json.dumps([{"event": event, "value": value}]),
    )
    app._run(states)
    if app.exception:
        raise AssertionError(app.exception)


def act(app, action, **payload):
    emit(app, "action", {"id": uuid4().hex, "action": action, "payload": payload})
    return app.session_state["customer_portal"]


def submit(app, key):
    return next(b for b in app.button if (b.key or "").startswith(f"FormSubmitter:{key}-")).click().run()


class WorkflowTests(unittest.TestCase):
    def configure_database(self):
        self.enterContext(patch.dict("os.environ", {"DATABASE_URL": isolated_dsn(self)}))
        self.enterContext(patch("customer_portal.config_value", return_value=""))

    def app(self, role):
        app = AppTest.from_file(APP, default_timeout=20).run()
        self.assertFalse(app.exception)
        emit(app, "registration", role)
        return app

    def find_python(self, buyer):
        self.assertEqual(act(buyer, "next", problem="Automate the reports")["step"], "brief")
        return act(buyer, "search", goal="Automate the reports with Python and SQL", data="", criterion="",
                   required=["python"], preferred=["sql"])

    def test_demo_task_flows_through_matching_and_updates_reputation(self):
        self.configure_database()
        buyer = self.app("customer")
        self.assertTrue(act(buyer, "next", problem=" ")["error"])
        state = self.find_python(buyer)
        self.assertEqual(state["mode"], "skills")
        self.assertEqual(state["matches"][0]["profile"]["id"], "demo-bridge")
        act(buyer, "choose", contractor="demo-bridge")
        self.assertTrue(act(buyer, "create", company="Demo company", email="invalid", target="95", metric="Accuracy", direction="max")["error"])
        act(buyer, "create", company="Demo company", email="team@example.com", target="95,5", metric="Accuracy", direction="max")
        self.assertEqual(act(buyer, "simulate")["pilot"]["status"], "submitted")
        self.assertEqual(act(buyer, "accept")["pilot"]["status"], "accepted")
        act(buyer, "new")
        self.assertEqual(self.find_python(buyer)["matches"][0]["profile"]["reputation"], {"completed": 5, "accepted": 5, "reached": 5})
        act(buyer, "home")
        self.assertNotIn("open_workflow", buyer.session_state)

    def test_published_team_sends_report_from_a_separate_session(self):
        self.configure_database()
        contractor = self.app("contractor")
        contractor.text_input(key="contractor_name").set_value("Demo engineer")
        contractor.text_input(key="contractor_role").set_value("Data analyst")
        contractor.text_input(key="contractor_stack").set_value("Python, SQL")
        contractor.selectbox(key="work_format").select("ИТ-отдел").run()
        contractor.text_input(key="contractor_team").set_value("Demo IT department")
        next(button for button in contractor.button if button.label == "Создать кабинет исполнителя").click().run()
        submit(contractor, "publish_contractor")
        self.assertFalse(contractor.exception)
        self.assertTrue(contractor.success)

        buyer = self.app("customer")
        profile = next(match["profile"] for match in self.find_python(buyer)["matches"] if not match["profile"]["demo"])
        self.assertEqual(profile["name"], "Demo IT department")
        act(buyer, "choose", contractor=profile["id"])
        act(buyer, "create", company="Demo company", email="team@example.com", target="5", metric="Minutes", direction="min")
        pilot_id = buyer.session_state["customer_portal"]["pilot_id"]
        contractor.run()
        next(field for field in contractor.text_input if field.label == "Фактическое значение KPI").set_value("3")
        next(field for field in contractor.text_area if field.label == "Краткий отчёт").set_value("The process takes three minutes.")
        submit(contractor, f"report_{pilot_id}")
        self.assertFalse(contractor.exception)
        self.assertEqual(act(buyer, "refresh")["pilot"]["status"], "submitted")
        self.assertTrue(act(buyer, "accept")["pilot"]["reached"])

    def test_mentor_role_still_opens(self):
        mentor = self.app("mentor")
        self.assertEqual(mentor.session_state["open_workflow"], "mentor")
        self.assertTrue(mentor.selectbox)
