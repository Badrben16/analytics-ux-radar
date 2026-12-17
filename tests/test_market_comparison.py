import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from radar_ui import source_link
from insights import news_window
from semantic import VERSION
from market_history import emerging
from market_comparison import compare_samples, publication_comparison
from briefings import skill_context, news_brief, demand_brief

NOW = datetime.now(timezone.utc)


def job(i, days, **fields):
    return {"id":str(i),"title":"Web Analyst","company":"A","active":True,"description_available":True,
            "analysis":{"version":VERSION},"skills":["Google Analytics","GA4","SQL"],
            "published_at":(NOW-timedelta(days=days)).isoformat(),"url":f"https://example.org/{i}",**fields}


def payload(rows):
    return {"generated_at":NOW.isoformat(),"jobs":rows,
            "sources":[{"company":c,"status":"OK"} for c in ("A","B")]}


class PeriodTest(unittest.TestCase):
    def test_equal_period_boundaries_and_same_firms(self):
        for d in (7,14,30,60):
            rows=[job(1,0),job(1,0),job(2,d-1),job(3,d),job(4,2*d-1,active=False),
                  job(5,2*d),job(6,-1),job(7,0,company="B"),job(8,0,analysis={}),
                  job(9,0,published_at=None,first_seen=NOW.isoformat()),job(10,0,verification="listed_unconfirmed")]
            r=publication_comparison(payload(rows),d)
            self.assertEqual((r["common"],r["available"],r["undated"],r["obsolete"]),(["A"],[2,3],1,1))
            self.assertEqual([x["id"] for x in r["a"]],["3","4"])
            self.assertEqual([x["id"] for x in r["b"]],["1","2"])
            self.assertEqual(len(publication_comparison(payload(rows),d,common=False)["b"]),3)
            self.assertTrue(all(x["delta"]==0 for x in r["rows"]))

    def test_missing_and_normalization(self):
        a,b=job(1,1),job(2,0,title="UX Designer",skills=["Figma"])
        self.assertFalse(compare_samples([a],[])["rows"])
        self.assertFalse(publication_comparison({"jobs":[a,b]},7)["rows"])
        r=compare_samples([a,a],[b,job(3,0,skills=[])])
        diffs={x["skill"]:x["delta"] for x in r["rows"]}
        self.assertEqual(diffs,{"SQL":-100,"Google Analytics (dont GA4)":-100,"Figma":50})
        self.assertEqual(skill_context([a,b],"SQL")["also"],1)
        self.assertIn("1",demand_brief([a],"Web Analyst")[1][0])

    def test_no_invented_trend_or_duplicate_collection_days(self):
        day={"date":NOW.date().isoformat(),"sources":[{"company":"A","status":"OK","new_jobs":[]}]}
        r=emerging({"days":[day]*5},7,today=NOW.date())
        self.assertFalse(r["ready"])
        self.assertEqual(r["observed_days"],[0,1])
        self.assertEqual(r["movements"],[])

    def test_news_evidence_and_unobserved_period(self):
        lane="UX / UI"
        a={"title":"Figma updates","published_at":NOW.isoformat(),"lane":lane,"url":"https://example.org/news"}
        rows=[a,a,{**a,"url":a["url"]+"?utm_campaign=dup","title":"Figma reprint"},
              {**a,"published_at":None,"title":"AI design"},{**a,"lane":"Web Analytics"},
              {**a,"title":"UX research","published_at":(NOW+timedelta(days=1)).isoformat()}]
        w=news_window(rows,lane,today=NOW.date())
        self.assertEqual((w["recent"],w["before"]),(1,0))
        self.assertEqual([r["topic"] for r in w["rows"]],["Figma et prototypage"])
        self.assertIsNone(w["rows"][0]["delta_pp"])
        self.assertIn("indisponible",news_brief(w,True)[1][-1])
        self.assertEqual(source_link({"url":"javascript:alert(1)"}),"")
        self.assertNotIn("<script>",source_link({**a,"title":"<script>"}))

    def test_interactive_comparisons(self):
        rows=[job(1,0),job(2,7),job(3,14),job(4,30),job(5,60),
              job(6,0,title="UX Designer",company="B",skills=["Figma"])]
        def snapshot(name,default):
            return (payload(rows) if name=="jobs.json" else default,"test")
        with patch("snapshots.snapshot",side_effect=snapshot):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=30).run()
            app.radio(key="navigation").set_value("369 Market Intelligence").run()
            for mode in ("Métiers","Recruteurs","Périodes"):
                app.radio(key="market_mode").set_value(mode).run()
                self.assertFalse(app.exception, str(app.exception))
                self.assertTrue(any("r-table" in m.value for m in app.markdown))
            for n in (7,14,30,60):
                app.selectbox(key="market_period").set_value(n).run()
                self.assertFalse(app.exception,str(app.exception))
                self.assertTrue(any("r-table" in m.value for m in app.markdown))
            app.radio(key="market_date").set_value("Premières observations").run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertTrue(any("n’a pas encore enregistré de journée" in msg.value for msg in app.info))
