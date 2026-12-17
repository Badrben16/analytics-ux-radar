import unittest
from bs4 import BeautifulSoup
from sources_v9 import HUB_URL, UX_URL, collect_hubsales, collect_department

def soup(text): return BeautifulSoup(text,"html.parser")

class SourceTest(unittest.TestCase):
    def test_hubsales_listing_and_date(self):
        def page(url):
            if url==HUB_URL: return soup('<a href="/posts/consultant-web-analytics-senior">Consultant Web Analytics Senior H/F Full time Paris Jun 20, 2024</a>')
            return soup('<h1>Consultant Web Analytics Senior H/F</h1><h2>Profil</h2><p>Maîtrise Tealium et GA4</p><h2>Rejoignez-nous</h2><p>Contact</p>')
        jobs=list(collect_hubsales(page))
        self.assertEqual(jobs[0][4],"2024-06-20")
        self.assertEqual(jobs[0][5],"Paris")
        self.assertNotIn("Contact",jobs[0][3])
    def test_empty_department_explicit(self):
        self.assertEqual(list(collect_department(lambda _:soup("<h2>Aucune offre correspondante</h2>"))),[])
        with self.assertRaises(ValueError): list(collect_department(lambda _:soup("<h2>Indisponible</h2>")))
    def test_invalid_hub_no_zero(self):
        with self.assertRaises(ValueError): list(collect_hubsales(lambda _:soup("<h1>Page changed</h1>")))
