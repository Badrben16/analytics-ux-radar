import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, date, timezone
from pathlib import Path
from unittest.mock import patch

from semantic import analyze, extract_skills, role_patterns
from market_history import update_ledger, emerging, build_db, read_ledger
from ai_enrichment import validate
from radar_core import decision_metrics


def payload(d, status="OK", jobs=()):
    return {"generated_at":d+"T09:00:00+00:00","sources":[{"company":"A","status":status}],"jobs":list(jobs)}

def job(i, d, skills=("GA4",)):
    return {"id":i,"company":"A","active":True,"first_seen":d+"T09:00:00+00:00","title":"Digital Analyst","skills":list(skills),"description_available":True}

class SemanticsTest(unittest.TestCase):
    def test_explicit_and_contextual(self):
        title="Digital Performance Consultant"
        desc="Mesure audience plan marquage collecte événements analyse parcours; Google Analytics 4, Tealium, consent mode et SQL."
        roles=role_patterns(title,desc,{"Analytics / Tracking":r"web analyst|tracking"})
        self.assertIn("Analytics / Tracking",[r["role"] for r in roles])
        evidence=extract_skills(title,desc,{"GA4":r"google analytics","Tealium":r"tealium","SQL":r"\bsql\b"})
        self.assertIn("GA4",evidence)
        self.assertIn("Consent Mode",evidence)
        self.assertNotIn("Google Analytics (version non précisée)",evidence)
        self.assertIn(evidence["GA4"]["mention"],desc)
    def test_legacy_and_false_acronym(self):
        e=extract_skills("Analyste","Google Analytics 360 et CRM pour zone GEO",{"GA4":r"google analytics","GEO":r"geo"})
        self.assertNotIn("GA4",e)
        self.assertIn("Google Analytics (version non précisée)",e)
        self.assertNotIn("GEO",e)
    def test_enrichment_requires_exact_quote(self):
        r=validate({"summary":"Résumé","role_assessment":"Analytics","suggestions":[{"skill":"GA4","evidence":"Google Analytics 4"},{"skill":"Inventée","evidence":"absente"}]},"Google Analytics 4")
        self.assertEqual(len(r["suggestions"]),1)
    def test_unrelated_title_not_contextual(self):
        self.assertEqual(role_patterns("Responsable recrutement","figma wireframe prototype design system accessibilité recherche utilisateur",{}),[])

class LedgerTest(unittest.TestCase):
    def test_baseline_and_same_day_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"
            l=update_ledger(p,payload("2026-01-01",jobs=[job("a","2026-01-01")]))
            self.assertEqual(l["days"][0]["sources"][0]["new_jobs"],[])
            l=update_ledger(p,payload("2026-01-02",jobs=[job("a","2026-01-01"),job("b","2026-01-02")]))
            l=update_ledger(p,payload("2026-01-02",jobs=[job("a","2026-01-01"),job("b","2026-01-02"),job("c","2026-01-02")]))
            self.assertEqual(len(l["days"]),2)
            self.assertEqual(len(l["days"][1]["sources"][0]["new_jobs"]),2)
            l=update_ledger(p,payload("2026-01-02","Erreur"))
            self.assertEqual(l["days"][1]["sources"][0]["status"],"OK")
            self.assertEqual(l["days"][1]["sources"][0]["latest_attempt"],"Erreur")
    def test_no_false_emergence_and_comparable_windows(self):
        ledger={"days":[]}
        for d in range(1,9):
            ledger["days"].append({"date":f"2026-01-{d:02}","sources":[{"company":"A","status":"OK","baseline":False,"new_jobs":[{"id":f"{d}-{i}","skills":["SQL"] if d<5 else ["RAG"]} for i in range(4)]}]})
        r=emerging(ledger,4,date(2026,1,8))
        self.assertTrue(r["ready"])
        self.assertEqual(r["signals"][0]["skill"],"RAG")
        self.assertEqual(r["signals"][0]["delta_pp"],100)
        self.assertFalse(emerging({"days":ledger["days"][-3:]},4,date(2026,1,8))["ready"])
    def test_sqlite_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"; db=Path(d)/"db.sqlite"
            j=job("a","2026-01-01")
            ledger=update_ledger(p,payload("2026-01-01",jobs=[j]))
            self.assertEqual(build_db(db,ledger,{"jobs":[j]},[{"date":"2026-01-01","count":2}]),"ok")
            with sqlite3.connect(db) as cn:
                self.assertEqual(cn.execute("SELECT COUNT(*) FROM job_skill").fetchone()[0],1)
                self.assertEqual(cn.execute("PRAGMA foreign_key_check").fetchall(),[])
    def test_unconfirmed_not_verified(self):
        j=job("a","2026-01-01"); j["verification"]="listed_unconfirmed"
        row=decision_metrics({},payload("2026-01-01",jobs=[j]),datetime(2026,1,1,12,tzinfo=timezone.utc))
        self.assertEqual(row["verified_jobs"],0)
