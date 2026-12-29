import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from radar_core import atomic_json, decision_metrics, valid_snapshot, snapshot_stamp
from digest import make_digest


class V8Test(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.jobs = {"generated_at": self.now.isoformat(), "sources": [
            {"company": "A", "status": "OK"}, {"company": "B", "status": "Erreur"}],
            "jobs": [{"company": "A", "active": True, "skills": ["GA4", "GA4", "SQL"]},
                     {"company": "B", "active": True, "skills": ["Figma"]},
                     {"company": "A", "active": False, "skills": ["Figma"]}]}

    def test_denominator_and_failures(self):
        row = decision_metrics({}, self.jobs, self.now)
        self.assertEqual(row["verified_jobs"], 1)
        self.assertEqual(row["unverified_jobs"], 1)
        self.assertEqual(row["skills"], {"GA4": 1, "SQL": 1})
        self.assertEqual(row["ats_ok"], 1)
        self.assertEqual(row["ats_total"], 2)

    def test_stale_jobs_not_verified(self):
        self.jobs["generated_at"] = (self.now - timedelta(days=3)).isoformat()
        self.assertEqual(decision_metrics({}, self.jobs, self.now)["verified_jobs"], 0)

    def test_history_contract(self):
        history = [{"date": "2026-01-03"}, {"date": "2026-01-01"}]
        self.assertTrue(valid_snapshot("history.json", history))
        self.assertEqual(snapshot_stamp("history.json", history).day, 3)
        self.assertFalse(valid_snapshot("news.json", history))
        self.assertFalse(valid_snapshot("jobs.json", {"jobs": [None]}))

    def test_atomic_failure_keeps_previous(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "snapshot.json"
            atomic_json(path, {"ok": True})
            before = path.read_text()
            with self.assertRaises(TypeError):
                atomic_json(path, {"not_serializable": object()})
            self.assertEqual(path.read_text(), before)
            self.assertEqual(list(Path(root).iterdir()), [path])

    def test_digest_has_scope_and_provenance(self):
        digest = make_digest({}, self.jobs)
        self.assertIn("GA4 : 1 offre(s) / 1", digest)
        self.assertIn("1/2 entreprises", digest)
        self.assertIn("pas sur tout le marché", digest)
        self.assertNotIn("Figma", digest)
