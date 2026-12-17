import unittest
from datetime import datetime, timezone
from skill_demand import current_sample, ranking, annual_matrix, historical_sample, evidence, role_match, role_emerging, heatmap_rows, coverage_rows

NOW=datetime(2026,12,17,tzinfo=timezone.utc)

def offer(i, title="Consultant Tracking et Web Analytics", **kwargs):
    return {"id":str(i),"company":"Exemple","title":title,"url":f"https://example.com/{i}","active":True,
            "description_available":True,"lanes":["Analytics / Tracking"],"skills":["GA4","Google Analytics","GTM"],
            "published_at":"2026-04-01","last_seen":NOW.isoformat(),**kwargs}

def payload(rows):
    return {"jobs":rows,"sources":[{"company":"Exemple","status":"OK"}],"generated_at":NOW.isoformat()}

class DemandTest(unittest.TestCase):
    def test_denominator_role_missing_and_dedup(self):
        rows=[offer(1),offer(1),offer(2,skills=[]),
              offer(3,description_available=False),offer(4,title="Data Analytics Engineer",skills=["SQL","Python"]),
              offer(5,title="UX Designer",skills=["Figma"]),
              offer(6,verification="listed_unconfirmed")]
        all_rows, described,_=current_sample(payload(rows),"Web Analyst",now=NOW)
        self.assertEqual(len(all_rows),3)
        self.assertEqual(len(described),2)
        stats=ranking(described)
        self.assertEqual({s["Compétence"] for s in stats},{"Google Analytics (dont GA4)","GTM"})
        self.assertTrue(all(s["Offres"]==1 and s["Base"]==2 and s["Part (%)"]==50 for s in stats))
        self.assertTrue(role_match(rows[4],"Web Analyst",related=True))
        self.assertFalse(role_match(rows[4],"Web Analyst"))

    def test_annual_unknown_and_published_date(self):
        rows=[offer(1,published_at="2026-04-01"),offer(2,published_at=None),
              offer(3,published_at="2017-05-01",active=False),offer(4,description_available=False)]
        historic=historical_sample(payload(rows),"Web Analyst")
        self.assertEqual(len(historic),2)
        bases,matrix=annual_matrix(historic)
        self.assertEqual(bases[2017],1)
        self.assertEqual(bases[2026],1)
        self.assertEqual(bases[2018],0)
        self.assertEqual(matrix[0]["2018"],"—")
        self.assertEqual(matrix[0]["2017"],"1/1 · 100 %")

    def test_evidence_and_no_fake_trends(self):
        rows=[offer(1)]
        self.assertEqual(evidence(rows,"GTM")[0]["Lien"],"https://example.com/1")
        self.assertFalse(evidence(rows,"Figma"))
        self.assertFalse(role_emerging({"days":[]},payload(rows),"Web Analyst",today=NOW.date())["ready"])

    def test_stale_data_not_current(self):
        old=payload([offer(1)])
        old["generated_at"]="2026-12-01"
        self.assertEqual(current_sample(old,"Web Analyst",now=NOW)[1],[])

    def test_role_scoped_growth_excludes_old_dictionary_and_other_roles(self):
        from datetime import date
        from semantic import VERSION
        all_rows=[]
        ledger={"days":[]}
        for day in range(1,9):
            new=[]
            for n in range(4):
                ident=f"{day}-{n}"
                all_rows.append(offer(ident))
                new.append({"id":ident,"skills":["GTM"] if day<5 else ["SQL"]})
            # These product-design offers must not be included in web totals.
            ux=f"ux-{day}"
            all_rows.append(offer(ux,title="UX Designer"))
            new.append({"id":ux,"skills":["Figma"]})
            ledger["days"].append({"date":f"2026-01-{day:02d}","sources":[{"company":"Exemple","status":"OK","baseline":False,"described":5,"skill_schema":VERSION,"new_jobs":new}]})
        result=role_emerging(ledger,payload(all_rows),"Web Analyst",days=4,today=date(2026,1,8))
        self.assertTrue(result["ready"])
        self.assertEqual((result["previous_n"],result["recent_n"]),(16,16))
        self.assertEqual(result["signals"][0]["skill"],"SQL")
        for day in ledger["days"][:4]:
            day["sources"][0]["skill_schema"]="9.1"
        self.assertFalse(role_emerging(ledger,payload(all_rows),"Web Analyst",days=4,today=date(2026,1,8))["ready"])

    def test_heatmap_preserves_missing_descriptions_and_unique_offers(self):
        a=offer(1,company="A",skills=["GA4","Google Analytics","GTM"])
        b=offer(2,company="B",description_available=False,skills=["GTM"])
        c=offer(3,company="A",skills=[])
        heat=heatmap_rows([a,a,b,c],[a,a,c],["Google Analytics (dont GA4)","GTM"])
        cell={(x["Entreprise"],x["Compétence"]):x for x in heat}
        self.assertEqual(cell["A","Google Analytics (dont GA4)"]["Cellule"],"1/2")
        self.assertEqual(cell["A","GTM"]["Part (%)"],50.0)
        self.assertIsNone(cell["B","GTM"]["Part (%)"])
        self.assertEqual(cell["B","GTM"]["Cellule"],"—")

    def test_coverage_failed_is_unknown_not_zero(self):
        rows=[offer(1,company="A"),offer(2,company="B",description_available=False)]
        j=payload(rows)
        j["sources"]=[{"company":"A","status":"OK"},{"company":"B","status":"OK"},
                      {"company":"C","status":"Erreur / à vérifier"},{"company":"D","status":"OK"}]
        coverage={r["Entreprise"]:r for r in coverage_rows(j,"Web Analyst",now=NOW)}
        self.assertEqual(coverage["B"]["État"],"Descriptions manquantes")
        self.assertIsNone(coverage["C"]["Offres du métier"])
        self.assertEqual(coverage["D"]["Offres du métier"],0)
        self.assertEqual(coverage["A"]["Descriptions"],1)

    def test_contextual_web_role_does_not_promote_generic_data_skills(self):
        self.assertTrue(role_match(offer(1,title="Consultant Analytics",skills=["GA4","GTM"]),"Web Analyst"))
        self.assertFalse(role_match(offer(2,title="Data Analyst",skills=["SQL","Python"]),"Web Analyst"))
