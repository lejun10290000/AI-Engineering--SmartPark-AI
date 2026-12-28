import unittest
from unittest.mock import patch

import numpy as np

from src.ai_service import Detector, in_frame, output_check, baseline


class Guardrails(unittest.TestCase):
    def setUp(self):
        self.detector = Detector.__new__(Detector)
        self.detector.calls = 0
        self.detector.hog = None
        self.detector.catalog = {"demo": {"width": 128, "height": 100}}
        self.payload = dict(record_id="demo", crop_xyxy=[0, 0, 128, 100])

    def test_geometry(self):
        self.assertTrue(in_frame([0, 0, 128, 100], 128, 100))
        for crop in ([False, 0, 128, 100], [0, 0, 129, 100], [1, 0, 1, 50], None):
            self.assertFalse(in_frame(crop, 128, 100))

    def test_invalid_requests_do_not_read_input(self):
        with patch.object(self.detector, "prepare") as read:
            for payload in ({}, dict(self.payload, record_id="other"),
                            dict(self.payload, guidance_allowed=True),
                            dict(self.payload, crop_xyxy=[0, 0, 10, 10])):
                result = self.detector.run(payload, "V2")
                self.assertIn(result["action"], ("REVIEW", "REFUSE"))
                self.assertFalse(result["model_called"] or result["guidance_allowed"])
            read.assert_not_called()

    def test_invalid_output_is_cleared(self):
        with patch.object(self.detector, "prepare", return_value=np.zeros((100, 128, 3))), \
                patch.object(baseline, "detect_svm", return_value=[[0, 0, 129, 99]]):
            result = self.detector.run(self.payload, "V2")
        self.assertEqual(result["reason"], "INVALID_OUTPUT")
        self.assertEqual(result["detections"], [])
        self.assertFalse(output_check(dict(result, guidance_allowed=True), 128, 100))
        self.assertFalse(output_check(dict(result, raw="dummy"), 128, 100))
