from dataclasses import replace
from functools import lru_cache
from uuid import uuid4
import os

from psycopg import Error as DatabaseError, connect
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from matching import Case, Profile, Reputation


DEMO_PROFILES = (
    Profile(
        "demo-funnel", "Контур аналитики", "ИТ-отдел",
        "Проверяем воронки, события веб-аналитики, конверсию и потери пользователей. Разбираем сбои переходов с помощью SQL.",
        ("analytics", "testing", "sql"),
        (Case("Потери пользователей на сайте", "Нашли переход, на котором терялись заявки. Сверили события и ответы сервера, восстановили измерение воронки."),),
        Reputation(5, 4, 3), demo=True,
    ),
    Profile(
        "demo-qa", "Алина Б. · QA", "Самостоятельный специалист",
        "Начинающий тестировщик. Проверяю пользовательские переходы, ошибки страниц и события веб-аналитики с помощью Python и pytest.",
        ("testing", "analytics", "python"),
        (Case("Проверка ссылок и переходов", "Пет-проект на Python проверяет переходы страниц и собирает отчёт с кодами ошибок.", "pet"),),
        demo=True,
    ),
    Profile(
        "demo-bridge", "Бюро интеграций", "ИТ-отдел",
        "Автоматизируем отчётность и обработку заявок. Интегрируем CRM и API, классифицируем обращения и извлекаем поля из документов.",
        ("integration", "automation", "documents", "nlp", "python", "sql"),
        (Case("Сортировка обращений из CRM", "Настроили интеграцию с CRM и распределение входящих текстовых обращений по типу запроса."),),
        Reputation(4, 4, 4), demo=True,
    ),
    Profile(
        "demo-flow", "Студия рабочих процессов", "ИТ-отдел",
        "Собираем пилоты по обработке документов, автоматизации ручных операций и интеграциям. Разбираем сбои веб-сценариев.",
        ("automation", "integration", "documents", "testing"),
        (Case("Извлечение данных из накладных", "Настроили обработку накладных и отправку распознанных полей через API."),),
        Reputation(3, 2, 2), demo=True,
    ),
)
DEMO_BY_ID = {profile.id: profile for profile in DEMO_PROFILES}


SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    description TEXT NOT NULL,
    skills JSONB NOT NULL,
    portfolio TEXT NOT NULL,
    url TEXT NOT NULL,
    passed_testing_demo BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS pilots (
    id TEXT PRIMARY KEY,
    created_order BIGINT GENERATED ALWAYS AS IDENTITY,
    owner TEXT NOT NULL,
    request_id TEXT NOT NULL,
    contractor TEXT NOT NULL,
    company TEXT NOT NULL,
    email TEXT NOT NULL,
    brief TEXT NOT NULL,
    metric TEXT NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('min', 'max')),
    target DOUBLE PRECISION NOT NULL,
    result DOUBLE PRECISION,
    report TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'submitted', 'accepted', 'rejected')),
    UNIQUE(owner, request_id)
);
CREATE INDEX IF NOT EXISTS pilots_contractor_status ON pilots(contractor, status);
"""


def database_url():
    if value := os.getenv("DATABASE_URL", "").strip():
        return value
    try:
        if value := str(st.secrets.get("DATABASE_URL", "")).strip():
            return value
    except StreamlitSecretNotFoundError:
        pass
    raise DatabaseError("DATABASE_URL is not configured")


@lru_cache(maxsize=16)
def initialize_schema(dsn):
    with connect(dsn, connect_timeout=3) as db:
        db.execute("SET LOCAL lock_timeout = '3s'")
        db.execute("SELECT pg_advisory_xact_lock(hashtext('micropilot:' || current_schema())::bigint)")
        db.execute(SCHEMA)


class PilotStore:
    def __init__(self, dsn=None):
        self.dsn = dsn or database_url()
        initialize_schema(self.dsn)

    def connect(self):
        return connect(self.dsn, connect_timeout=3, row_factory=dict_row)

    def publish(self, owner, name, kind, description, skills, portfolio, url, passed_testing_demo=False):
        with self.connect() as db:
            db.execute(
                """INSERT INTO profiles (id, owner, name, kind, description, skills, portfolio, url, passed_testing_demo)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT(owner) DO UPDATE SET name=excluded.name, kind=excluded.kind,
                     description=excluded.description, skills=excluded.skills,
                     portfolio=excluded.portfolio, url=excluded.url, passed_testing_demo=excluded.passed_testing_demo""",
                (uuid4().hex, owner, name, kind, description, Jsonb(skills), portfolio, url, bool(passed_testing_demo)),
            )

    def catalog(self, owner):
        with self.connect() as db:
            public = db.execute("SELECT * FROM profiles WHERE owner != %s", (owner,)).fetchall()
            outcomes = db.execute(
                """SELECT contractor, status, metric, direction, target, result, report
                   FROM pilots WHERE status IN ('accepted', 'rejected')
                   AND (NOT starts_with(contractor, 'demo-') OR owner = %s) ORDER BY created_order DESC""", (owner,),
            ).fetchall()

        profiles = list(DEMO_PROFILES)
        for item in public:
            portfolio = (
                (Case("Пет-проект", item["portfolio"] or "Репозиторий проекта", "pet", item["url"]),)
                if item["portfolio"] or item["url"] else ()
            )
            profiles.append(Profile(
                item["id"], item["name"], item["kind"], item["description"],
                tuple(item["skills"]), portfolio,
                passed_testing_demo=bool(item["passed_testing_demo"]),
            ))

        by_profile = {}
        for item in outcomes:
            by_profile.setdefault(item["contractor"], []).append(item)
        return [with_outcomes(profile, by_profile.get(profile.id, ())) for profile in profiles]

    def create_pilot(self, owner, request_id, contractor, company, email, brief, metric, direction, target):
        with self.connect() as db:
            if contractor not in DEMO_BY_ID and not db.execute(
                "SELECT 1 FROM profiles WHERE id = %s AND owner != %s", (contractor, owner),
            ).fetchone():
                raise ValueError("Исполнитель больше недоступен. Повторите поиск.")
            db.execute(
                """INSERT INTO pilots (id, owner, request_id, contractor, company, email, brief, metric, direction, target)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT(owner, request_id) DO NOTHING""",
                (uuid4().hex, owner, request_id, contractor, company, email, brief, metric, direction, target),
            )
            return db.execute(
                "SELECT id FROM pilots WHERE owner = %s AND request_id = %s", (owner, request_id),
            ).fetchone()["id"]

    def customer_pilot(self, owner, pilot_id):
        with self.connect() as db:
            row = db.execute(
                """SELECT pilots.*, profiles.name FROM pilots LEFT JOIN profiles ON profiles.id = pilots.contractor
                   WHERE pilots.owner = %s AND pilots.id = %s""", (owner, pilot_id),
            ).fetchone()
        if not row:
            raise ValueError("Пилот недоступен в этой сессии.")
        data = dict(row)
        profile = DEMO_BY_ID.get(data["contractor"])
        data["demo"] = profile is not None
        data["name"] = profile.name if profile else data["name"]
        return data

    def contractor_pilots(self, owner):
        with self.connect() as db:
            return db.execute(
                """SELECT pilots.* FROM pilots JOIN profiles ON profiles.id = pilots.contractor
                   WHERE profiles.owner = %s ORDER BY pilots.created_order DESC""", (owner,),
            ).fetchall()

    def submit_report(self, owner, pilot_id, result, report):
        with self.connect() as db:
            updated = db.execute(
                """UPDATE pilots SET status = 'submitted', result = %s, report = %s
                   WHERE id = %s AND status = 'active' AND contractor IN (SELECT id FROM profiles WHERE owner = %s)""",
                (result, report, pilot_id, owner),
            )
            if not updated.rowcount:
                raise ValueError("Пилот уже передан на приёмку или недоступен.")

    def submit_demo_report(self, owner, pilot_id):
        with self.connect() as db:
            db.execute(
                """UPDATE pilots SET status = 'submitted', result = target, report = %s
                   WHERE id = %s AND owner = %s AND starts_with(contractor, 'demo-') AND status = 'active'""",
                ("Демо-отчёт: контрольное измерение достигло согласованного целевого значения.", pilot_id, owner),
            )

    def decide(self, owner, pilot_id, accepted):
        status = "accepted" if accepted else "rejected"
        with self.connect() as db:
            updated = db.execute(
                "UPDATE pilots SET status = %s WHERE id = %s AND owner = %s AND status = 'submitted'",
                (status, pilot_id, owner),
            )
            if not updated.rowcount and not db.execute(
                "SELECT 1 FROM pilots WHERE id = %s AND owner = %s AND status = %s", (pilot_id, owner, status),
            ).fetchone():
                raise ValueError("Решение уже принято или пилот недоступен.")


def reached_target(pilot):
    if pilot["result"] is None:
        return None
    if pilot["direction"] == "min":
        return pilot["result"] <= pilot["target"]
    return pilot["result"] >= pilot["target"]


def with_outcomes(profile, outcomes):
    accepted = [pilot for pilot in outcomes if pilot["status"] == "accepted"]
    reputation = Reputation(
        profile.reputation.completed + len(outcomes),
        profile.reputation.accepted + len(accepted),
        profile.reputation.reached + sum(reached_target(pilot) is True for pilot in accepted),
    )
    cases = tuple(
        Case(pilot["metric"], f"Заказчик принял пилот. Фактическое значение KPI: {pilot['result']:g}.")
        for pilot in accepted[:3]
    )
    return replace(profile, reputation=reputation, cases=cases + profile.cases)
