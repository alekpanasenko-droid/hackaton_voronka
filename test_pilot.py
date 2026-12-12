import json
import tempfile
import unittest
from base64 import b64decode
from pathlib import Path
from unittest.mock import Mock, patch

from pilot_ai import draft_pilot
from pilot_catalog import MENTOR, VOICE
from pilot_diagnostic import TURN_FIELDS, advance, begin, missing_field
from pilot_domain import (
    PilotError, accept_work, agree_terms, assign_work, company_extract, create_demo_customer, invite, open_pilot,
    post_message,
    refund, release, request_revision, reserve, respond, review_work, save_terms,
    submit_company_extract, submit_work, verified, verified_experience, verify,
)
from pilot_matching import rank
from pilot_market import assess_market, implementation_range, market_subject, price_bounds, public_address, source_rows, verify_price
from pilot_sandbox import PRACTICE, REVIEW_ITEMS, grade_sample
from pilot_storage import StaleWorkspace, WorkspaceStore
from pilot_yandex import DiagnosticModel, OFFLINE_LABEL, YANDEX_LABEL, yandex_credentials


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
            "MICROPILOT_LOCAL_AI_MODEL": "",
        })
        ai.start()
        self.addCleanup(ai.stop)
        self.env_path = Path(temp.name) / ".env"
        default_env = patch("pilot_yandex.DEFAULT_ENV_FILE", self.env_path)
        default_env.start()
        self.addCleanup(default_env.stop)
        self.data["task"]["draft"] = draft_pilot(self.answers)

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

    def test_outgoing_appointment_pilot_matches_voice_profiles(self):
        chat = advance(
            begin(),
            "Колл-центр вручную звонит клиентам, чтобы подтвердить запись. "
            "На операторов уходит 600\u202f000 ₽ в год. Время: не знаю. "
            "Хотим передать исходящий обзвон боту и уложиться в 300\u202f000 ₽ в год. "
            "Хотим проверить нагрузку в часы пик. Подзадача: нет",
            Mock(configured=False),
        )
        self.assertEqual("600\u202f000 ₽ в год", chat["answers"]["money_spent"])
        draft = draft_pilot(chat["answers"])
        self.assertIn("300\u202f000 ₽ в год", draft["goal"])
        self.assertIn("исходящих звонках", draft["scope"])
        self.assertIn("статусов", draft["acceptance"])
        self.assertIn("по часам", draft["acceptance"])
        self.data["task"]["draft"] = draft
        matches, _ = rank(self.data, [VOICE], 40000, 7)
        self.assertEqual(
            {"demo-voice-appointments", "demo-voice-contact-center", "demo-voice-capacity"},
            {match["candidate"] for match in matches},
        )

    def test_demo_customer_can_invite_with_bundled_extract(self):
        create_demo_customer(self.data)
        extract = company_extract(self.data)
        self.assertTrue(extract["demo"])
        self.assertEqual("pending", extract["status"])
        self.assertEqual(self.data["profiles"]["customer"]["inn"], extract["inn"])
        self.assertTrue(b64decode(extract["pdf_base64"]).startswith(b"%PDF-"))
        self.assertFalse(verified(self.data, "customer", "organization"))
        self.data["task"]["matches"], _ = rank(self.data, ["Тестирование"], 13000, 4)
        invite(self.data, "demo-qa")
        self.assertIn("demo-qa", self.data["offers"])

    def test_diagnostic_asks_about_costs_and_accepts_unknown_estimates(self):
        model = Mock(configured=False)
        conversation = begin()
        self.assertEqual("problem", missing_field(conversation["answers"]))
        conversation = advance(conversation, "Ошибки при переходе", model)
        self.assertEqual("costs", missing_field(conversation["answers"]))
        self.assertIn("Сколько времени и денег", conversation["messages"][-1]["content"])
        conversation = advance(conversation, "Не знаю", model)
        self.assertIsNone(missing_field(conversation["answers"]))
        self.assertEqual("", conversation["answers"]["time_spent"])
        self.assertEqual("", conversation["answers"]["money_spent"])
        self.assertIn("пока не оценены", draft_pilot(conversation["answers"])["baseline"])
        conversation = advance(conversation, "Нашли оценку. Уходит 4 часа и 5 000 рублей в неделю.", model)
        self.assertEqual("4 часа", conversation["answers"]["time_spent"])
        self.assertEqual("5 000 рублей в неделю", conversation["answers"]["money_spent"])
        conversation = advance(conversation, "Цель: снизить долю ошибок до 3%", model)
        self.assertIn("3%", conversation["answers"]["goal"])
        model.complete.assert_not_called()

    def test_diagnostic_can_draft_after_one_free_text_message(self):
        model = Mock(configured=False)
        conversation = advance(
            begin(),
            "Вручную сверяем отчёты и тратим около 6 часов в неделю и 30 тыс. рублей в месяц. Есть выгрузка CSV.",
            model,
        )
        self.assertIsNone(missing_field(conversation["answers"]))
        draft = draft_pilot(conversation["answers"])
        self.assertIn("Вручную сверяем отчёты", draft["scope"])
        self.assertIn("около 6 часов в неделю", draft["baseline"])
        self.assertIn("30 тыс. рублей в месяц", draft["baseline"])
        self.assertIn("Есть выгрузка CSV", draft["data"])
        model.complete.assert_not_called()

    def test_dental_call_center_draft_covers_voice_ai_workflow_and_acceptance(self):
        offline = Mock(configured=False)
        conversation = advance(begin(), "Слишком много трачу денег на колл-центр стоматологии.", offline)
        self.assertEqual("costs", missing_field(conversation["answers"]))
        conversation = advance(conversation, "Около 60 000 рублей в месяц и 30 часов в неделю.", offline)
        self.assertIsNone(missing_field(conversation["answers"]))
        draft = draft_pilot(conversation["answers"])
        self.assertIn("голосового ИИ-ассистента", draft["scope"])
        self.assertIn("свободные слоты", draft["scope"])
        self.assertIn("Запросы о симптомах или лечении", draft["scope"])
        self.assertIn("60 000 рублей в месяц", draft["baseline"])
        self.assertIn("30 часов в неделю", draft["baseline"])
        self.assertIn("обезличенные расшифровки", draft["data"])
        self.assertIn("стоимость обработки звонка", draft["acceptance"])
        self.assertIn("тестовые сценарии", draft["subtask"])

    def test_generated_ai_solution_survives_unknown_costs_and_preserves_known_data(self):
        model = Mock(configured=True, label=YANDEX_LABEL)
        model.complete.return_value = dict.fromkeys(TURN_FIELDS, "") | {
            "problem": "Дорогой колл-центр стоматологии",
            "data": "Есть журнал вызовов",
            "draft_scope": "Внедрить голосового ИИ для записи и передачи сложных звонков администратору.",
            "draft_goal": "Освободить время администраторов.",
            "draft_data": "Подключить тестовую телефонию и обезличить расшифровки.",
            "draft_acceptance": "Типовой звонок заканчивается записью. При ошибке звонок передаётся человеку.",
            "draft_subtask": "Собрать проверочные звонки.",
        }
        conversation = advance(begin(), "Дорогой колл-центр стоматологии. Есть журнал вызовов.", model)
        conversation = advance(conversation, "Не знаю", model)
        draft = draft_pilot(conversation["answers"], conversation["suggestions"])
        self.assertIn("Внедрить голосового ИИ", draft["scope"])
        self.assertIn("Есть журнал вызовов", draft["data"])
        self.assertIn("тестовую телефонию", draft["data"])
        self.assertIn("При ошибке звонок передаётся человеку", draft["acceptance"])
        self.assertEqual("Собрать проверочные звонки.", draft["subtask"])
        model.complete.assert_called_once()

    def test_ai_proposals_cannot_fill_in_missing_current_costs_or_customer_systems(self):
        model = Mock(configured=True, label=YANDEX_LABEL)
        model.complete.return_value = dict.fromkeys(TURN_FIELDS, "") | {
            "problem": "Дорогой колл-центр",
            "data": "Есть CRM",
            "process": "ИИ уже принимает звонки",
            "time_spent": "unknown",
            "money_spent": "слишком много",
            "draft_scope": "Внедрить голосового ИИ для типовых звонков.",
            "draft_data": "Проверить интеграцию с CRM, если она есть.",
        }
        conversation = advance(begin(), "Трачу слишком много денег на колл-центр стоматологии.", model)
        self.assertEqual("costs", missing_field(conversation["answers"]))
        self.assertNotIn("process", conversation["answers"])
        self.assertNotIn("data", conversation["answers"])
        self.assertNotIn("time_spent", conversation["answers"])
        self.assertNotIn("money_spent", conversation["answers"])
        self.assertIn("Проверить интеграцию", conversation["suggestions"]["data"])

    def test_draft_keeps_steps_but_discards_unconfirmed_numeric_targets(self):
        draft = draft_pilot(
            {"problem": "Дорогие звонки", "money_spent": "180 000 ₽ в месяц"},
            {
                "scope": "Внедрить голосового ИИ. 1. Подключить телефонию. 2. Проверить передачу оператору. "
                         "Границы пилота: обработать 30% звонков за 2 недели.",
                "acceptance": "Сравнить стоимость с заявленными 180 000 ₽ в месяц. Снизить расходы до 50 000 ₽.",
            },
        )
        self.assertIn("\n1. Подключить телефонию.\n2. Проверить передачу оператору.", draft["scope"])
        self.assertNotIn("30%", draft["scope"])
        self.assertIn("180 000 ₽", draft["acceptance"])
        self.assertNotIn("50 000 ₽", draft["acceptance"])

    def test_local_diagnostic_recovers_skipped_facts_from_an_existing_conversation(self):
        initial = "Заказы обрабатываются медленно. Хотим сократить время до 5 минут. Есть таблица Excel."
        conversation = begin({"problem": initial})
        conversation["messages"].insert(0, {"role": "user", "content": initial})
        updated = advance(conversation, "Сейчас вручную переносим заказы. Замера пока нет.", Mock(configured=False))
        self.assertEqual("", updated["answers"]["baseline"])
        self.assertEqual("Хотим сократить время до 5 минут", updated["answers"]["goal"])
        self.assertEqual("Есть таблица Excel", updated["answers"]["data"])
        self.assertIsNone(missing_field(updated["answers"]))
        self.assertEqual("", updated["answers"]["time_spent"])

    def test_diagnostic_uses_model_facts_and_keeps_context_on_outage(self):
        model = Mock(configured=True, label=YANDEX_LABEL, fallback_label=OFFLINE_LABEL)
        model.complete.return_value = dict.fromkeys(TURN_FIELDS, "") | {
            "problem": "ломается редирект", "process": "переходе из каталога",
            "reply": "Измеряли долю ошибок за последнюю неделю?",
        }
        conversation = advance(begin(), "На переходе из каталога ломается редирект.", model)
        self.assertEqual("YandexGPT 5.1 Pro", conversation["source"])
        self.assertEqual("costs", missing_field(conversation["answers"]))
        self.assertIn("Сколько времени и денег", conversation["messages"][-1]["content"])
        self.assertNotIn("последнюю неделю", conversation["messages"][-1]["content"])
        model.complete.return_value = None
        conversation = advance(conversation, "Уходит 5 часов в неделю, сумму ещё не оценили.", model)
        self.assertEqual("переходе из каталога", conversation["answers"]["process"])
        self.assertEqual("5 часов в неделю", conversation["answers"]["time_spent"])
        self.assertEqual("", conversation["answers"]["money_spent"])
        self.assertIsNone(missing_field(conversation["answers"]))
        self.assertIn("недоступна", conversation["source"])

    def test_diagnostic_answers_customer_question_with_history_and_without_recording_a_proposal(self):
        model = Mock(configured=True, label=YANDEX_LABEL)
        model.complete.return_value = dict.fromkeys(TURN_FIELDS, "") | {
            "reply": "Можно измерить долю заказов, которые пропадают после оплаты.",
        }
        conversation = begin()
        conversation["answers"].update(problem="Пропадает заказ при оплате", process="Оплата в корзине")
        conversation["messages"].extend([
            {"role": "user", "content": "Пропадает заказ при оплате"},
            {"role": "assistant", "content": "Есть ли уже замеры?"},
        ])
        updated = advance(conversation, "Какой показатель посоветуешь?", model)
        self.assertIn("Можно измерить долю заказов, которые пропадают после оплаты.", updated["messages"][-1]["content"])
        self.assertEqual(conversation["answers"], updated["answers"])
        prompt = model.complete.call_args.args[0]
        self.assertEqual(conversation["messages"], prompt[1:-1])
        self.assertEqual("Какой показатель посоветуешь?", prompt[-1]["content"])

    def test_diagnostic_keeps_answering_when_draft_is_ready(self):
        model = Mock(configured=True, label=YANDEX_LABEL)
        model.complete.return_value = dict.fromkeys(TURN_FIELDS, "") | {
            "goal": "Сократить ошибки до 3%",
            "reply": "Принял цель 3%. Для приёмки сравните доли ошибок на одной выборке.",
        }
        updated = advance(begin(self.answers | {"time_spent": "3 часа", "money_spent": ""}), "Цель: сократить ошибки до 3%. Как принять работу?", model)
        self.assertIsNone(missing_field(updated["answers"]))
        self.assertEqual("Сократить ошибки до 3%", updated["answers"]["goal"])
        self.assertIn("Для приёмки", updated["messages"][-1]["content"])

    def test_local_diagnostic_endpoint_uses_the_same_response_schema_without_cloud_credentials(self):
        with patch.dict("os.environ", {
            "MICROPILOT_LOCAL_AI_MODEL": "test-model", "MICROPILOT_LOCAL_AI_URL": "http://127.0.0.1:8082/v1/",
            "YC_FOLDER_ID": "test-cloud-folder", "YC_API_KEY": "test-cloud-key",
        }):
            model = DiagnosticModel()
        with patch("pilot_yandex.requests.post") as post:
            response = dict.fromkeys(TURN_FIELDS, "") | {"reply": "Обсудим варианты."}
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"choices": [{"message": {"content": json.dumps(response)}}]}
            updated = advance(begin(), "С чего лучше начать?", model)
        self.assertEqual("Локальный ИИ", updated["source"])
        self.assertIn("Обсудим варианты.", updated["messages"][-1]["content"])
        self.assertEqual(("http://127.0.0.1:8082/v1/chat/completions",), post.call_args.args)
        self.assertEqual({}, post.call_args.kwargs["headers"])
        payload = post.call_args.kwargs["json"]
        self.assertEqual("test-model", payload["model"])
        self.assertIn("reply", payload["response_format"]["json_schema"]["schema"]["required"])

    def test_diagnostic_reads_project_env_without_additional_launch_flags(self):
        self.env_path.write_text(
            "YC_FOLDER_ID=test-folder\nYC_API_KEY=test-key\n", encoding="utf-8"
        )
        self.assertEqual(("test-folder", "test-key"), yandex_credentials())
        self.assertTrue(DiagnosticModel().configured)

        with patch.dict("os.environ", {"YC_API_KEY": "test-environment-key"}):
            self.assertEqual(("test-folder", "test-environment-key"), yandex_credentials())

        self.env_path.write_text(
            "YC_FOLDER_ID=replace_with_yandex_folder_id\nYC_API_KEY=replace_with_yandex_api_key\n",
            encoding="utf-8",
        )
        self.assertFalse(DiagnosticModel().configured)

    def test_market_uses_only_search_citations_and_substantiated_prices(self):
        source = "https://provider.ru/case"
        fixture = {
            "title": "Интеграция", "scope": "Подключение к CRM", "kind": "offer",
            "unit": "implementation", "price_quote": "Настройка от 50 000 ₽", "comparable": True,
        }
        rows = source_rows({
            "sources": [
                {**fixture, "url": source},
                {**fixture, "url": "https://uncited.ru/case"},
            ],
        }, {source: "Прайс исполнителя"})
        self.assertEqual(len(rows), 1)
        with patch("pilot_market.public_page_text", return_value="Об интеграции расскажем при встрече."):
            self.assertIsNone(implementation_range([verify_price(rows[0])]))
        with patch("pilot_market.public_page_text", return_value="Настройка от 50 000 ₽ в месяц."):
            self.assertIsNone(implementation_range([verify_price(rows[0])]))
        with patch("pilot_market.public_page_text", return_value="Настройка от 50 000 ₽."):
            verified = verify_price(rows[0])
        self.assertEqual(verified["bounds"], (50000, None))
        self.assertEqual(implementation_range([verified])["low"], 50000)

    def test_market_budget_separates_monthly_costs_and_duplicate_providers(self):
        self.assertEqual(price_bounds("Внедрение 200–400 тыс. рублей"), (200000, 400000))
        self.assertIsNone(price_bounds("Подписка 15 000 ₽ в месяц"))
        first = {
            "host": "one.ru", "url": "https://one.ru/price", "bounds": (100000, 180000),
            "kind": "offer", "comparable": True,
        }
        duplicate = {**first, "url": "https://one.ru/other", "bounds": (20000, 30000)}
        another = {**first, "host": "two.ru", "url": "https://two.ru/case", "bounds": (140000, 200000), "kind": "case"}
        subscription = {**first, "host": "three.ru", "url": "https://three.ru/tariff", "bounds": (1000, 1000), "kind": "tariff"}
        estimate = implementation_range([first, duplicate, another, subscription])
        self.assertEqual((estimate["low"], estimate["high"], estimate["count"]), (100000, 200000, 2))
        self.assertEqual(estimate["urls"], [first["url"], another["url"]])

    def test_market_lookup_excludes_private_destinations_and_customer_description(self):
        private_result = [(None, None, None, None, ("127.0.0.1", 443))]
        with (
            patch("pilot_market.socket.getaddrinfo", return_value=private_result),
            patch("pilot_market.requests.get") as request,
        ):
            self.assertIsNone(public_address("internal.example"))
            request.assert_not_called()
        subject = market_subject({"scope": "ИИ для обработки счетов. Связь hello@example.com.\n\nИсходная проблема — ООО Секрет"})
        self.assertIn("ИИ для обработки счетов", subject)
        self.assertNotIn("hello@example.com", subject)
        self.assertNotIn("ООО Секрет", subject)

    def test_market_retries_with_price_focus_when_cases_omit_the_budget(self):
        case = {
            "url": "https://provider.ru/case", "host": "provider.ru", "kind": "case",
            "confirmed_price": "", "comparable": True, "bounds": None,
        }
        offer = {
            "url": "https://vendor.ru/price", "host": "vendor.ru", "kind": "offer",
            "confirmed_price": "настройка от 100 000 ₽", "comparable": True, "bounds": (100000, None),
        }
        with (
            patch("pilot_market.yandex_credentials", return_value=("folder", "dummy")),
            patch("pilot_market.research_sources", side_effect=[
                ({"reason": "Проверить экономию времени операторов."}, [case]),
                ({}, [offer]),
            ]) as research,
        ):
            result = assess_market("ИИ для обработки обращений")
        self.assertEqual(result["implementation"]["low"], 100000)
        self.assertEqual(len(result["sources"]), 2)
        self.assertEqual(result["reason"], "Проверить экономию времени операторов.")
        self.assertTrue(research.call_args.kwargs["pricing_focus"])

    def test_requirements_filter_and_missing_baseline(self):
        self.assertIn("Замерить исходное значение", self.data["task"]["draft"]["baseline"])
        matches, _ = rank(self.data, ["Тестирование"], 13000, 4)
        self.assertEqual(["demo-qa"], [match["candidate"] for match in matches])
        self.assertTrue(matches[0]["evidence"][0]["verified"])
        self.assertEqual([], rank(self.data, ["Данные и SQL"], 13000, 4)[0])
        self.answers["independent"] = False
        self.data["task"]["draft"] = draft_pilot(self.answers)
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

    def test_invitation_chat_accepts_messages_before_acceptance(self):
        submit_company_extract(self.data, "1234567890", "example.pdf", b"%PDF-1.7\n")
        self.data["task"]["matches"], _ = rank(self.data, ["Тестирование"], 40000, 7)
        candidate = "demo-qa"
        invite(self.data, candidate)
        customer = ("customer", "customer")
        contractor = ("contractor", candidate)
        with self.assertRaises(PilotError):
            post_message(self.data, candidate, ("contractor", "demo-studio"), "Хочу написать в чужой чат.")
        post_message(self.data, candidate, customer, "Проверим детали задачи?")
        post_message(self.data, candidate, contractor, "Готова обсудить.")
        with self.assertRaises(PilotError):
            open_pilot(self.data, candidate)
        respond(self.data, candidate, "declined")
        with self.assertRaises(PilotError):
            post_message(self.data, candidate, contractor, "Обсуждение закрыто.")
        respond(self.data, candidate, "accepted")
        post_message(self.data, candidate, customer, "Перейдём к условиям.")
        self.assertEqual(["customer", "contractor", "customer"], [
            message["role"] for message in self.data["offers"][candidate]["messages"]
        ])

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
