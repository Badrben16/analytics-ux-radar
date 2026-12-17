import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import jobs_radar as j

class JobsTest(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as d, patch.object(j,"PATH",Path(d)/"jobs.json"), patch.object(j,"SOURCES",[("Test","fake","test")]):
            row=(1,"UX Designer","https://example.com/job","Figma, Figma et RGAA",None,"Paris")
            with patch.object(j,"collect",return_value=[row]):
                j.refresh()
                first=j.load()["jobs"][0]
                j.refresh()
                self.assertEqual(len(j.load()["jobs"]),1)
                self.assertEqual(j.load()["jobs"][0]["first_seen"],first["first_seen"])
                self.assertEqual(set(first["skills"]),{"Figma","Accessibilité"})
            with patch.object(j,"collect",side_effect=RuntimeError("offline")):
                with self.assertRaises(RuntimeError): j.refresh()
                self.assertTrue(j.load()["jobs"][0]["active"])
            with patch.object(j,"collect",return_value=[]):
                j.refresh()
                self.assertFalse(j.load()["jobs"][0]["active"])

    def test_workable_public_description(self):
        class Response:
            text='<script type="application/ld+json">{"@type":"JobPosting","description":"SQL et GA4"}</script>'
            def raise_for_status(self): pass
        with patch.object(j.requests,"get",return_value=Response()):
            self.assertEqual(j.workable_description("test","XYZ"),"SQL et GA4")
        class Empty(Response):
            text="<html>Listing without job description</html>"
        with patch.object(j.requests,"get",return_value=Empty()):
            self.assertEqual(j.workable_description("test","XYZ"),"")

    def test_workable_requests_public_feed_details(self):
        with patch.object(j,"get",return_value={"jobs":[{"description":"SQL","title":"Consultant"}]}) as request:
            self.assertEqual(len(j.workable_jobs("test")),1)
            request.assert_called_once_with("https://www.workable.com/api/accounts/test",details="true")
