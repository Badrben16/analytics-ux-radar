import unittest
from skill_timeline import EVENTS, ROLES, SKILLS, SOURCES, STAGES, YEARS, evidence_rows, matrix_rows, selected_events

class SkillTimelineTests(unittest.TestCase):
    def test_exact_ten_years_for_both_roles(self):
        self.assertEqual(YEARS, tuple(range(2017, 2027)))
        for role in ROLES:
            self.assertEqual(set(YEARS), {e.year for e in selected_events(role)})
            rows = matrix_rows(role)
            self.assertEqual(len(rows), len(SKILLS[role]))
            self.assertEqual(list(rows[0]), ["Compétence", *map(str, YEARS)])

    def test_landmarks_have_explicit_sources(self):
        self.assertEqual(len(EVENTS), len(set((e.role, e.skill, e.year, e.label) for e in EVENTS)))
        for e in EVENTS:
            self.assertIn(e.role, ROLES)
            self.assertIn(e.skill, SKILLS[e.role])
            self.assertIn(e.stage, STAGES)
            self.assertIn(e.year, YEARS)
            self.assertIn(e.source_id, SOURCES)
            self.assertTrue(SOURCES[e.source_id].url.startswith("https://"))
            self.assertTrue(SOURCES[e.source_id].date)
            self.assertTrue(e.fact and e.label)

    def test_filters_and_unknowns(self):
        role = ROLES[0]
        skill = "IA & automatisation"
        rows = matrix_rows(role, ["Émergence / lancement"], [skill])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["2017"], "—")
        self.assertIn("ChatGPT", rows[0]["2022"])
        self.assertEqual(matrix_rows(role, skills=[]), [])
        self.assertFalse(selected_events(role, stages=[]))
        self.assertEqual(matrix_rows(role, stages=[])[0]["2026"], "—")
        with self.assertRaises(ValueError):
            selected_events("Inconnu")

    def test_evidence_contains_provenance(self):
        for role in ROLES:
            events = selected_events(role)
            rows = evidence_rows(events)
            self.assertEqual(len(rows), len(events))
            for row, event in zip(rows, events):
                self.assertEqual(row["Lien"], SOURCES[event.source_id].url)
                self.assertEqual(row["Année"], event.year)
                self.assertTrue(row["Nature de la source"])
                self.assertTrue(row["Date de la source / du jalon"])
