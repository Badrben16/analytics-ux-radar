import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from datetime import datetime, timezone

class NavigationTest(unittest.TestCase):
    def test_pages(self):
        now=datetime.now(timezone.utc).isoformat()
        news={"generated_at":now,"items":[{"title":"UX research design systems","summary":"An English article on usability and user research.","url":"https://example.com/article","published_at":now,"watch":"Example","source_type":"official-watch","lane":"UX / UI","categories":["UX / UI"],"score":3}]}
        jobs={"generated_at":now,"sources":[{"company":"Example","status":"OK"}],"jobs":[{"id":"test","company":"Example","title":"UX Designer","location":"Paris","published_at":now,"first_seen":now,"active":True,"lanes":["UX / UI / Design"],"skills":["Figma"],"url":"https://example.com/job","description_available":True,"description_excerpt":"Build accessible interfaces."}]}
        def fixture(name,default): return (jobs if name=="jobs.json" else [] if name=="history.json" else default if name=="market_history.json" else news,"Test")
        with patch("snapshots.snapshot",side_effect=fixture):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=30).run()
            self.assertFalse(app.exception, str(app.exception))
            self.assertTrue(any("Vue d’ensemble" in s.value for s in app.title))
            self.assertTrue(all(any("Résumé "+label in m.value for m in app.markdown) for label in ("UX/UI","Web Analytics")))
            app.button(key="read_UX/UI").click().run()
            self.assertEqual(app.radio(key="news_section").value,"UX / UI")
            app.sidebar.radio[0].set_value("Vue d’ensemble").run()
            app.radio(key="overview_role").set_value("UX/UI").run()
            self.assertFalse(app.exception, str(app.exception))
            self.assertEqual(app.metric[0].value,"1")
            app.radio(key="overview_role").set_value("Web Analytics").run()
            self.assertFalse(app.exception, str(app.exception))
            self.assertEqual(app.metric[0].value,"0")
            app.sidebar.radio[0].set_value("Jobs & Concurrents").run()
            self.assertFalse(app.exception, str(app.exception))
            self.assertTrue(any("UX Designer" in s.value for s in app.subheader))
            for page in ("Benchmark concurrence", "Digest Teams / email", "369 Market Intelligence", "Trends", "Compétences demandées"):
                app.sidebar.radio[0].set_value(page).run()
                self.assertFalse(app.exception, str(app.exception))
            app.radio(key="demand_role").set_value("UX/UI Designer").run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertTrue(any("Carte de chaleur" in s.value for s in app.subheader))
            app.sidebar.radio[0].set_value("Évolution métiers").run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertTrue(any("Chronologie" in t.label for t in app.tabs))
            app.radio(key="evolution_days").set_value(7).run()
            self.assertFalse(app.exception,str(app.exception))
            app.sidebar.radio[0].set_value("Actualités").run()
            for section in ("Web Analytics","CRO & Convergence","UX / UI"):
                app.radio(key="news_section").set_value(section).run()
                self.assertFalse(app.exception,str(app.exception))
            self.assertFalse(app.exception,str(app.exception))
            self.assertTrue(any("UX research design systems" in s.value for s in app.subheader))
            app.sidebar.radio[0].set_value("À propos du Radar").run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertTrue(any("À propos du Radar" in s.value for s in app.title))
