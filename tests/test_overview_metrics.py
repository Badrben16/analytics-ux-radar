import unittest
from overview_metrics import overview_scope

class OverviewTest(unittest.TestCase):
    def test_scoped_news_jobs_and_history(self):
        news={"items":[{"lane":"Web Analytics"},{"lane":"UX / UI"},{"lane":"Convergence"}]}
        jobs={"jobs":[{"id":"a","company":"A","title":"UX Designer"},{"id":"b","company":"B","title":"Web Analyst"}],"sources":[{"company":"A","status":"OK"}]}
        history=[{"date":"2026-01-01","count":9,"lanes":{"UX / UI":{"count":2},"Web Analytics":{"count":4}}},
                 {"date":"2026-01-02","count":9}]
        n,j,h=overview_scope(news,jobs,history,"UX/UI")
        self.assertEqual(len(n["items"]),1)
        self.assertEqual(j["jobs"][0]["id"],"a")
        self.assertEqual(h,[{"Date":"2026-01-01","Publications":2}])
        self.assertEqual(j["sources"],jobs["sources"])
        n,j,h=overview_scope(news,jobs,history,"Web Analytics")
        self.assertEqual(j["jobs"][0]["id"],"b")
        self.assertEqual(h[0]["Publications"],4)
        self.assertEqual(len(overview_scope(news,jobs,history,"Tous les métiers")[2]),2)
