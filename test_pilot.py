import tempfile
import unittest
from base64 import b64decode
from pathlib import Path
from unittest.mock import Mock, patch

from pilot_ai import draft_pilot
from pilot_catalog import MENTOR
from pilot_diagnostic import TURN_FIELDS, advance, begin, missing_field
from pilot_domain import (
    PilotError, accept_work, agree_terms, assign_work, company_extract, invite, open_pilot, post_message,
    refund, release, request_revision, reserve, respond, review_work, save_terms,
    submit_company_extract, submit_work, verified, verified_experience, verify,
)
from pilot_matching import rank
from pilot_sandbox import PRACTICE, REVIEW_ITEMS, grade_sample
from pilot_storage import StaleWorkspace, WorkspaceStore


class PilotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = WorkspaceStore(local_path=Path(temp.name) / "demo.sqlite3")
        self.code = self.store.create()
        _, self.data = self.store.load(self.code)
        self.data["profiles"]["customer"] = {"company": "Учебная компания"}
        self.data["profiles"]["mentor"] = MENTOR
        self.answers = {
            "problem": "Пропадают пользовательские переходы на сайт",
            "process": "Проверка ссылок", "baseline": "", "goal": "Найти все ошибочные переходы",
            "data": "Тестовая таблица HTTP-ответов",
            "independent": True,
        }
        ai = patch.dict("os.environ", {
            "MICROPILOT_AI_KEY": "", "YC_FOLDER_ID": "", "YC_API_KEY": "", "MICROPILOT_YC_ENV_FILE": "",
        })
        ai.start()
        self.addCleanup(ai.stop)
        self.data["task"]["draft"], _ = draft_pilot(self.answers)

    def agreement(self):
        submit_company_extract(self.data, "1234567890", "example.pdf", b"%PDF-1.7\n")
        verify(self.data, "mentor", "success")
        verified_experience(self.data, "mentor", "Выдуманная рекомендация")
        matches, _ = rank(self.data, ["Тестирование"], 40000, 7)
        self.data["task"]["matches"] = matches
        invite(self.data, "demo-qa")
        respond(self.data, "demo-qa", "accepted")
        open_pilot(self.data, "demo-qa")
        terms = {**self.data["pilot"]["proposal"], "mentor_percent": 20}
        save_terms(self.data, terms)
        agree_terms(self.data, ("contractor", "demo-qa"))
        agree_terms(self.data, ("mentor", "mentor"))
        return terms

    def test_diagnostic_chat_stops_to_ask_about_missing_measurement(self):
        model = Mock(configured=False)
        conversation = begin()
        self.assertEqual("problem", missing_field(conversation["answers"]))
        for text in ("Ошибки при переходе", "Клик из каталога", "Замера ещё нет",
                     "Снизить долю ошибок до 5%", "HTTP-коды из тестовой выборки", "Нет"):
            conversation = advance(conversation, text, model)
        self.assertIsNone(missing_field(conversation["answers"]))
        self.assertEqual("", conversation["answers"]["baseline"])
        self.assertIs(False, conversation["answers"]["independent"])
        conversation = advance(conversation, "Цель: снизить долю ошибок до 3%", model)
        self.assertIn("3%", conversation["answers"]["goal"])
        model.complete.assert_not_called()

    def test_diagnostic_uses_model_facts_and_keeps_context_on_outage(self):
        model = Mock(configured=True)
        model.complete.return_value = dict.fromkeys(TURN_FIELDS, "") | {
            "problem": "Ошибка редиректа", "process": "Переход из каталога", "question_field": "baseline",
            "question": "Измеряли долю ошибок за последнюю неделю?",
        }
        conversation = advance(begin(), "На переходе из каталога ломается редирект.", model)
        self.assertEqual("YandexGPT 5.1 Pro", conversation["source"])
        self.assertEqual("baseline", missing_field(conversation["answers"]))
        self.assertIn("последнюю неделю", conversation["messages"][-1]["content"])
        model.complete.return_value = None
        conversation = advance(conversation, "Замера нет", model)
        self.assertEqual("Переход из каталога", conversation["answers"]["process"])
        self.assertEqual("", conversation["answers"]["baseline"])
        self.assertEqual("goal", missing_field(conversation["answers"]))
        self.assertIn("недоступна", conversation["source"])

    def test_requirements_filter_and_missing_baseline(self):
        self.assertIn("Замерить исходное значение", self.data["task"]["draft"]["baseline"])
        matches, _ = rank(self.data, ["Тестирование"], 13000, 4)
        self.assertEqual(["demo-qa"], [match["candidate"] for match in matches])
        self.assertTrue(matches[0]["evidence"][0]["verified"])
        self.assertEqual([], rank(self.data, ["Данные и SQL"], 13000, 4)[0])
        self.answers["independent"] = False
        self.data["task"]["draft"], _ = draft_pilot(self.answers)
        matches, _ = rank(self.data, [], 40000, 7)
        self.assertFalse(any(match["junior"] for match in matches))

    def test_approval_and_revision_to_single_paid_case(self):
        terms = self.agreement()
        with self.assertRaises(PilotError):
            post_message(self.data, "demo-qa", ("contractor", "demo-studio"), "Что в заявке?")
        save_terms(self.data, {**terms, "days": terms["days"] + 1})
        with self.assertRaises(PilotError):
            reserve(self.data)
        agree_terms(self.data, ("contractor", "demo-qa"))
        agree_terms(self.data, ("mentor", "mentor"))
        reserve(self.data)
        result = {"contribution": "Проверил строки", "metrics": "2 ошибки", "material": "Строки 102 и 104"}
        with self.assertRaises(PilotError):
            submit_work(self.data, "demo-qa", result)
        assign_work(self.data, "demo-qa", "Тестирование", "Проверить строки")
        submit_work(self.data, "demo-qa", result)
        with self.assertRaises(PilotError):
            accept_work(self.data)
        request_revision(self.data, "mentor", "Приложите вторую строку.")
        submit_work(self.data, "demo-qa", result)
        review_work(self.data, list(REVIEW_ITEMS), "Сходимость подтверждена.")
        accept_work(self.data)
        with self.assertRaises(PilotError):
            accept_work(self.data)
        release(self.data)
        pilot = self.data["pilot"]
        self.assertEqual("paid", pilot["status"])
        self.assertEqual(1, len(self.data["cases"]["demo-qa"]))
        self.assertEqual(2, len(pilot["submissions"]))
        self.assertEqual(pilot["escrow"]["reserved"], sum(pilot["settlement"].values()))

    def test_refund_has_no_case_or_release(self):
        self.agreement()
        reserve(self.data)
        refund(self.data, "Отмена демонстрационного пилота.")
        self.assertEqual("refunded", self.data["pilot"]["status"])
        self.assertEqual({}, self.data["cases"])
        with self.assertRaises(PilotError):
            release(self.data)

    def test_esia_cancellation_and_outage_keep_previous_attributes(self):
        verify(self.data, "mentor", "cancelled")
        self.assertNotIn("identity", self.data["verification"]["mentor"])
        verify(self.data, "mentor", "success")
        verify(self.data, "mentor", "unavailable")
        attributes = self.data["verification"]["mentor"]
        self.assertEqual("unavailable", attributes["attempt"])
        self.assertEqual("demo", attributes["identity"]["status"])
        self.assertNotIn("experience", attributes)

    def test_company_extract_is_required_for_demo_invites_and_stays_pending(self):
        self.data["verification"]["customer"] = {"organization": {"status": "demo"}}
        with self.assertRaisesRegex(PilotError, "загрузите выписку ЕГРЮЛ"):
            invite(self.data, "demo-qa")
        with self.assertRaisesRegex(PilotError, "формате PDF"):
            submit_company_extract(self.data, "1234567890", "example.pdf", b"not a PDF")
        with self.assertRaisesRegex(PilotError, "10 цифр"):
            submit_company_extract(self.data, "12345", "example.pdf", b"%PDF-1.7\n")

        pdf = b"%PDF-1.7\n"
        submit_company_extract(self.data, "1234567890", "example.pdf", pdf)
        self.store.save(self.code, 0, self.data)
        _, saved = self.store.load(self.code)
        extract = company_extract(saved)
        self.assertEqual("pending", extract["status"])
        self.assertEqual(pdf, b64decode(extract["pdf_base64"]))
        self.assertFalse(verified(saved, "customer", "organization"))

    def test_holdout_and_concurrent_save(self):
        self.assertFalse(grade_sample(PRACTICE, "102,104", 39)["passed"])
        self.assertTrue(grade_sample(PRACTICE, "104, 102", 40)["passed"])
        current, snapshot = self.store.load(self.code)
        self.store.save(self.code, current, self.data)
        with self.assertRaises(StaleWorkspace):
            self.store.save(self.code, current, snapshot)
        self.assertEqual(self.data, self.store.load(self.code)[1])
        self.assertEqual({}, self.store.load(self.store.create())[1]["profiles"])
