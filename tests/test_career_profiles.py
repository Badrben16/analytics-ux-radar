from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from career_profiles import (WEB, UX, CRO, BOTH, HYBRID, FOCUSES, anchors, current, matches,
                             observations, pair_counts, archive_series)
from market_history import update_ledger
from semantic import VERSION

NOW=datetime.now(timezone.utc)


def job(i, title="Product Owner", skills=("Figma","GA4"), **kwargs):
    return {"company":"A", "title":title,"id":str(i),"skills":list(skills),"url":f"https://example.org/{i}",
            "active":True,"description_available":True,"published_at":NOW.isoformat(),
            "analysis":{"version":VERSION},**kwargs}


def payload(rows):
    return {"jobs":rows,"sources":[{"company":c,"status":"OK"} for c in ("A","B")],"generated_at":NOW.isoformat()}


class ProfileTest(unittest.TestCase):
    def test_strict_hybrid_and_verified_dedup(self):
        for skill in ("SQL","Tracking","GTM","A/B Testing","Server-side","Reporting / dashboards"):
            self.assertFalse(matches(job(1,skills=["Figma",skill]),HYBRID))
        self.assertFalse(matches(job(2,company="Contentsquare",skills=["Contentsquare","Figma"]),HYBRID))
        self.assertFalse(matches(job(2,title="Consultant expérimenté",skills=["SQL"]),CRO))
        rows=[job(1),job(1),job(2,active=False),job(3,description_available=False),
              job(4,company="E"), job(5,verification="listed_unconfirmed"),
              job(6,skills=["Google Analytics","GA4","Figma"],company="B")]
        found=current(payload(rows),HYBRID)
        self.assertEqual(len(found),2)
        self.assertEqual(pair_counts(found),[{"Mesure web":"Google Analytics (dont GA4)","UX/UI":"Figma","Offres":2,"Recruteurs":2}])
        self.assertFalse(current({**payload(rows),"generated_at":"2018-01-01"},HYBRID))

    def test_archive_dates_and_daily_totals(self):
        rows=[job(1),job(2,"UX Designer",["Figma"]),job(3,published_at=None),
              job(4,analysis={"version":"old"}),job(5,company="B",active=False)]
        monthly=archive_series(payload(rows),HYBRID)
        self.assertEqual([monthly[-1]["Base"],monthly[-1]["Fiches du profil"]],[3,2])
        self.assertIsNone(monthly[-2]["Fiches du profil"])
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"ledger.json"
            ledger=update_ledger(file,payload(rows[:2]))
            ledger=update_ledger(file,payload(rows[:3]))
            self.assertEqual(len(ledger["days"]),1)
            self.assertEqual(observations(ledger,HYBRID)[0]["Fiches actives"],2)
            self.assertEqual(observations(ledger,UX)[0]["Fiches actives"],1)
            self.assertEqual(observations(ledger,WEB)[0]["Fiches actives"],0)
            for s in ledger["days"][0]["sources"]:
                s.pop("profiles")
            self.assertIsNone(observations(ledger,HYBRID)[0]["Fiches actives"])

    def test_filter_follows_navigation_and_scopes_evidence(self):
        rows=[job(1),job(2,"UX Designer",["Figma"]),job(3,"Web Analyst",["GA4"]),
              job(4,"Consultant CRO",["Matomo","CRO"])]
        def snapshot(name,default):
            return (payload(rows) if name=="jobs.json" else default,"test")
        with patch("snapshots.snapshot",side_effect=snapshot):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=30).run()
            app.radio(key="navigation").set_value("369 Market Intelligence").run()
            app.radio(key="market_focus").set_value(HYBRID).run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertEqual(len(app.selectbox(key="job_"+HYBRID).options),1)
            app.radio(key="navigation").set_value("Évolution métiers").run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertEqual(app.radio(key="evolution_focus").value,HYBRID)
            for f in (CRO,WEB,BOTH,UX):
                app.radio(key="evolution_focus").set_value(f).run()
                self.assertFalse(app.exception,str(app.exception))
            app.radio(key="navigation").set_value("369 Market Intelligence").run()
            self.assertEqual(app.radio(key="market_focus").value,UX)
            for f in FOCUSES:
                app.radio(key="market_focus").set_value(f).run()
                self.assertFalse(app.exception,str(app.exception))
