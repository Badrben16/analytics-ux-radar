import unittest
from datetime import date
from urllib.parse import urlparse, parse_qs

from benchmark_metrics import skill_stats, matrix_stats, filter_offers
from trends_history import comparison_url, parse_csv

class BenchmarkMetricTests(unittest.TestCase):
    def test_count_over_100_is_not_percentage(self):
        rows=[{"id":str(i),"company":"A","skills":["GA4","GA4","SQL"],"lanes":["Analytics / Tracking"]} for i in range(120)]
        rows += [{"id":str(i),"company":"A","skills":["Figma"],"lanes":["UX / UI / Design"]} for i in range(120,250)]
        rows.append(rows[0].copy())  # duplicate offer
        stats={row["Compétence"]:row for row in skill_stats(rows)}
        self.assertEqual(stats["GA4"]["Offres distinctes"],120)
        self.assertEqual(stats["GA4"]["Base (offres)"],250)
        self.assertEqual(stats["GA4"]["Part (%)"],48.0)
        self.assertGreater(sum(x["Part (%)"] for x in stats.values()),100)
        self.assertTrue(all(0<=x["Part (%)"]<=100 for x in stats.values()))
        matrix=matrix_stats(rows,["GA4"])[0]
        self.assertEqual(matrix["Cellule"],"120/250 · 48.0 %")
    def test_scope_and_dedup(self):
        rows=[{"id":"1","company":"A","url":"https://example.com/job?utm_source=x","skills":["GA4"],"lanes":["Analytics / Tracking","UX / UI / Design"]},
              {"id":"2","company":"A","url":"https://example.com/job","skills":["GA4"],"lanes":["Analytics / Tracking"]},
              {"id":"3","company":"A","skills":["Python"],"lanes":["Data / IA"]}]
        self.assertEqual(len(filter_offers(rows,"Web Analytics + UX/UI")),1)
        self.assertEqual(len(filter_offers(rows,"Tous les métiers du radar")),2)

class HistoricalTrendTests(unittest.TestCase):
    def test_url_compares_full_time_in_one_request(self):
        params=parse_qs(urlparse(comparison_url("FR",date(2026,12,17))).query)
        self.assertEqual(params["date"],["2017-01-01 2026-12-17"])
        self.assertEqual(params["geo"],["FR"])
        self.assertIn("web analyst",params["q"][0])
        self.assertIn("ux designer",params["q"][0])
    def test_real_format_with_metadata_and_censored_index(self):
        s='Catégorie : Toutes les catégories\n\nMois,web analyst: (France),UX designer: (France)\n2017-01,3,7\n2017-02,<1,100\n'
        r=parse_csv(s.encode("utf-8"))
        self.assertEqual(r["rows"][0]["Date"],"2017-01-01")
        self.assertEqual(r["rows"][0]["Web Analytics"],3)
        self.assertIsNone(r["rows"][1]["Web Analytics"])
        self.assertEqual(r["rows"][1]["Web Analytics (source)"],"<1")
    def test_reject_out_of_range(self):
        with self.assertRaises(ValueError):
            parse_csv(b"Month,Web analyst,UX designer\n2017-01,120,0\n2017-02,1,1")
    def test_reject_incomparable_export(self):
        with self.assertRaises(ValueError):
            parse_csv(b"Month,Web analyst\n2017-01,1\n2017-02,2")
