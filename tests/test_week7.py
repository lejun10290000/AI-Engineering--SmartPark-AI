import unittest
from unittest.mock import patch
import nbformat
from scripts.verify_public_evidence import ROOT, load, records, sha
from src.ai_service_v2 import enhanced_service, inspection_map, review


class Week7(unittest.TestCase):
    def test_release(self):
        for name, expected in load("config/week7_bundle.json")["sha256"].items():
            if name.endswith((".pdf", ".png")):
                import hashlib
                actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            else:
                actual = sha(name)
            self.assertEqual(actual, expected, name)
        old = records("evaluation/week6_integration_results.csv")
        new = records("evaluation/week7_v2_results.csv")
        self.assertEqual(len(new), 18)
        for a, b in zip(old, new, strict=True):
            for key in ("item_id", "action", "model_calls", "reason"):
                self.assertEqual(a[key], b[key])
            self.assertEqual(b["v2_f1"], a["f1"])
            self.assertEqual(b["occupancy"], "UNKNOWN")
            self.assertEqual(b["guidance_allowed"], "False")
            self.assertEqual(b["passed"], "1")
            self.assertEqual(b["same_detector_output"], "1")
        self.assertEqual(new[8]["route"], "RECAPTURE")
        self.assertEqual(new[9]["route"], "CHECK_WHOLE_CROP")
        nb = nbformat.read(ROOT / "notebooks/week7_ai_enhancement.ipynb", as_version=4)
        nbformat.validate(nb)
        for cell in nb.cells:
            if cell.cell_type == "code":
                compile(cell.source, "week7", "exec")
                self.assertTrue(cell.execution_count and cell.outputs)
                self.assertFalse(any(o.output_type == "error" for o in cell.outputs))

    def test_public_snapshot(self):
        import ast
        import json
        from collections import Counter
        nb = nbformat.read(ROOT / "notebooks/week7_ai_enhancement.ipynb", as_version=4)
        cell = next(c for c in nb.cells if c.cell_type == "code")
        snapshot = next(ast.literal_eval(n.value) for n in ast.parse(cell.source).body
                        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "snapshot")
        expected = {"evaluation/week7_" + name for name in (
            "v2_results.csv", "summary.json", "map_checks.json", "controls.csv",
            "contract_tests.csv", "enhancement_checks.csv")} | {"config/week7_review.json"}
        self.assertEqual(set(snapshot), expected)
        for path, data in snapshot.items():
            self.assertEqual((ROOT / path).read_text(encoding="utf8"), data)
        counts = json.loads(snapshot["evaluation/week7_map_checks.json"])
        tasks = records("evaluation/week7_v2_results.csv")[:10]
        self.assertEqual(counts["routes"], Counter(r["route"] for r in tasks))
        self.assertEqual((counts["rendered"], counts["suppressed"]), (8, 2))

    def test_refused(self):
        with patch("src.ai_service_v2.integrated_service", return_value={"action":"REFUSE"}):
            packet = enhanced_service(None)
        self.assertEqual(packet["review"]["route"], "STOP")
        self.assertEqual(packet["review"]["frame_xyxy"], [])
        with self.assertRaises(ValueError):
            inspection_map(packet, 100, 100)

    def test_projection(self):
        result = dict(action="ALLOW", reason="PROPOSALS_ONLY", model="HOG-SVM v1",
                      config="V2", version="service-v1", schema="boxes-v1",
                      input_policy="input-v1", output_policy="output-v1",
                      coordinates="crop_xyxy_px_half_open", guidance_allowed=False,
                      model_called=True, detections=[dict(label="car", box=[1,2,48,96])])
        info = review(result, [10,20,58,116])
        self.assertEqual(info["frame_xyxy"], [[11,22,58,116]])
        with self.assertRaises(ValueError):
            inspection_map({"review":info}, 57, 116)
        result["guidance_allowed"] = True
        with self.assertRaises(ValueError):
            review(result, [10,20,58,116])
