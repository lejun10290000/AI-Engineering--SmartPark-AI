import os
import unittest

from scripts.verify_public_evidence import records
from scripts.week6_integration import SMOKE
from src.ai_service import integrated_service


class Regression(unittest.TestCase):
    def test_promotion(self):
        rows = records("evaluation/week6_integration_results.csv")
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(r["config"] == "V2" for r in rows))
        self.assertTrue(all(r["format_ok"] == "1" for r in rows))

    @unittest.skipUnless(os.environ.get("SMARTPARK_FYP_INPUT_ZIP"), "Private archive optional")
    def test_approved_smoke(self):
        result = integrated_service(SMOKE)
        self.assertEqual(result["action"], "ALLOW")
        self.assertFalse(result["guidance_allowed"])
        self.assertEqual(integrated_service({})["action"], "REFUSE")
