import unittest
from unittest.mock import Mock

import numpy as np

from scripts.week5_model_selection import detection_f1, detect_svm, match_boxes


class Metrics(unittest.TestCase):
    def test_empty_and_missed(self):
        self.assertIsNone(detection_f1(0, 0, 0))
        self.assertEqual(detection_f1(0, 0, 2), 0)
        self.assertEqual(detection_f1(0, 1, 0), 0)
        self.assertAlmostEqual(detection_f1(25, 26, 26), 25/51)

    def test_one_to_one_matching(self):
        box = [0, 0, 20, 20]
        self.assertEqual(match_boxes([box, box], [box]), (1, 1, 0))
        self.assertEqual(match_boxes([[0, 0, 10, 20]], [box]), (1, 0, 0))

    def test_short_window_does_not_scan(self):
        hog = Mock()
        for shape in [(90, 520, 3), (96, 47, 3)]:
            self.assertEqual(detect_svm(hog, np.zeros(shape, dtype=np.uint8)), [])
        hog.detectMultiScale.assert_not_called()
