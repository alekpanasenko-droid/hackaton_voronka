from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest

from matching import Reputation
from migrate_sqlite import migrate
from pilot_store import PilotStore
from postgres_fixture import isolated_dsn


class PilotStoreTests(unittest.TestCase):
    def setUp(self):
        self.dsn = isolated_dsn(self)
        self.store = PilotStore(self.dsn)
        self.store.publish("worker", "Test team", "ИТ-отдел", "Python automation", ["python"], "", "")
        self.contractor = next(profile.id for profile in self.store.catalog("buyer") if not profile.demo)

    def start_pilot(self, request="first", provider=None):
        return self.store.create_pilot("buyer", request, provider or self.contractor, "Company", "team@example.com", "Task", "Minutes", "min", 5)

    def test_acceptance_is_owned_idempotent_and_persisted(self):
        pilot = self.start_pilot()
        self.assertEqual(self.start_pilot(), pilot)
        self.assertEqual(len(self.store.contractor_pilots("worker")), 1)
        with self.assertRaises(ValueError):
            self.store.decide("buyer", pilot, accepted=True)
        with self.assertRaises(ValueError):
            self.store.submit_report("other worker", pilot, 4, "Report")
        self.store.submit_report("worker", pilot, 4, "Report")
        with self.assertRaises(ValueError):
            self.store.decide("worker", pilot, accepted=True)
        self.store.decide("buyer", pilot, accepted=True)
        self.store.decide("buyer", pilot, accepted=True)
        with self.assertRaises(ValueError):
            self.store.decide("buyer", pilot, accepted=False)
        reopened = PilotStore(self.dsn)
        profile = next(profile for profile in reopened.catalog("another buyer") if not profile.demo)
        self.assertEqual(profile.reputation, Reputation(1, 1, 1))
        self.assertEqual(len(profile.cases), 1)

    def test_rejected_pilot_counts_only_as_completed(self):
        pilot = self.start_pilot()
        self.store.submit_report("worker", pilot, 4, "Report")
        self.store.decide("buyer", pilot, accepted=False)
        second = self.start_pilot(request="second")
        self.store.submit_report("worker", second, 6, "Report missed the target")
        self.store.decide("buyer", second, accepted=True)
        profile = next(profile for profile in self.store.catalog("another buyer") if not profile.demo)
        self.assertEqual(profile.reputation, Reputation(2, 1, 0))
        self.assertEqual(len(profile.cases), 1)

    def test_simulated_rating_does_not_change_other_buyers_catalogs(self):
        pilot = self.start_pilot(provider="demo-funnel")
        self.store.submit_demo_report("other buyer", pilot)
        self.assertEqual(self.store.customer_pilot("buyer", pilot)["status"], "active")
        self.store.submit_demo_report("buyer", pilot)
        self.store.decide("buyer", pilot, accepted=True)
        own = next(profile for profile in self.store.catalog("buyer") if profile.id == "demo-funnel")
        other = next(profile for profile in self.store.catalog("other buyer") if profile.id == "demo-funnel")
        self.assertEqual(own.reputation, Reputation(6, 5, 4))
        self.assertEqual(other.reputation, Reputation(5, 4, 3))

    def test_import_preserves_legacy_reputation_and_is_safe_to_retry(self):
        folder = self.enterContext(TemporaryDirectory())
        source_path = Path(folder) / "legacy.sqlite3"
        with closing(sqlite3.connect(source_path)) as source:
            source.executescript("""
                CREATE TABLE profiles (id, owner, name, kind, description, skills, portfolio, url);
                CREATE TABLE pilots (id, owner, request_id, contractor, company, email, brief, metric,
                                     direction, target, result, report, status);
                INSERT INTO profiles VALUES ('legacy-profile', 'legacy-worker', 'Legacy team', 'Team',
                                             'Automation', '["python"]', '', '');
                INSERT INTO pilots VALUES ('legacy-pilot', 'legacy-buyer', 'request', 'legacy-profile', 'Demo',
                                           'team@example.com', 'Task', 'Minutes', 'min', 5, 4, 'Report', 'accepted');
            """)

        self.assertEqual(migrate(source_path, self.store), (1, 1))
        self.assertEqual(migrate(source_path, self.store), (0, 0))
        profile = next(p for p in self.store.catalog("buyer") if p.id == "legacy-profile")
        self.assertEqual(profile.skills, ("python",))
        self.assertEqual(profile.reputation, Reputation(1, 1, 1))
