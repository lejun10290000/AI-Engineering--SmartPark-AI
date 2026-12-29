import importlib.util
import os
import unittest

import nbformat
import pandas as pd

from scripts.verify_public_evidence import ROOT, verify


def notebook(n):
    return nbformat.read((ROOT / "notebooks/week5_model_selection.ipynb") if n == 5 else next((ROOT / "notebooks").glob(f"week{n}*.ipynb")), as_version=4)


class Evidence(unittest.TestCase):
    def test_release(self):
        verify()

    def test_notebooks(self):
        for week in range(3, 7):
            nb = notebook(week)
            nbformat.validate(nb)
            code = [c for c in nb.cells if c.cell_type == "code"]
            for c in code:
                compile(c.source, "cell", "exec")
                self.assertFalse(any(o.output_type == "error" for o in c.outputs))
            if week in (4, 5, 6):
                self.assertEqual([c.execution_count for c in code], list(range(1, len(code)+1)))
                self.assertTrue(any(o.output_type == "display_data" for c in code for o in c.outputs))

    @unittest.skipUnless(importlib.util.find_spec("pandera") or os.getenv("CI"), "Pandera unavailable")
    def test_schema_rejects_a_false_flag(self):
        import pandera.pandas as pa
        source = notebook(4).cells[5].source
        env = dict(pa=pa)
        exec(source[:source.index("def ")], env)
        rules = list(env["RULES"])
        self.assertEqual(len(rules), 7)
        env["profile"] = pd.DataFrame({k: [True, True] for k in rules})
        block = source[source.index("schema = pa."):source.index("failure_rows =")]
        exec(block, env)
        self.assertEqual(env["pandera_failures"], [])
        env["profile"].loc[1, rules[0]] = False
        exec(block, env)
        self.assertEqual(env["pandera_failures"], [{"column": rules[0], "index": 1}])

    def test_t4_replay_matches_inference_code(self):
        nb = nbformat.read(ROOT / "notebooks/week5_rtdetr_t4.ipynb", as_version=4)
        nbformat.validate(nb)
        cells = [c for c in nb.cells if c.cell_type == "code"]
        review = [c for c in cells if "t4-inference" not in c.metadata.get("tags", [])]
        self.assertEqual([c.execution_count for c in review], [1, 2, 3])
        for c in review:
            compile(c.source, "review", "exec")
            self.assertTrue(c.outputs)
            self.assertFalse(any(o.output_type == "error" for o in c.outputs))
        self.assertIn("Verified original download", review[1].outputs[0].text)
        self.assertIn("image/png", review[2].outputs[0].data)
        replay = [c for c in cells if "t4-inference" in c.metadata.get("tags", [])]
        self.assertTrue(all(not c.outputs for c in replay))
        code = "\n".join(c.source for c in replay)
        compile(code, "replay", "exec")
        recorded = (ROOT / "scripts/colab_t4.py").read_text(encoding="utf8")
        self.assertEqual(code.strip(), recorded.split("\n", 1)[1].strip())

    def test_published_outputs_protected(self):
        import contextlib
        import io
        from unittest.mock import patch
        from scripts import week5_model_selection as cpu
        from scripts.score_t4 import score
        with self.assertRaises(ValueError):
            score("unused", ROOT / "evaluation")
        for flag in ("--results-csv", "--summary-json"):
            args = ["runner", "--input-zip", "unused", flag, str(ROOT / "evaluation/blocked")]
            with patch("sys.argv", args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                cpu.main()
            self.assertEqual(err.exception.code, 2)

    def test_cpu_default_is_private_run_directory(self):
        import argparse
        from unittest.mock import patch
        from scripts import week5_model_selection as cpu
        with patch("sys.argv", ["runner", "--input-zip", "unused"]), \
                patch.object(argparse.ArgumentParser, "parse_args", autospec=True) as parse:
            class Checked(Exception):
                pass

            def inspect(parser):
                for name in ("results_csv", "summary_json"):
                    self.assertEqual(parser.get_default(name).parent.as_posix(), "runs/week5")
                raise Checked

            parse.side_effect = inspect
            with self.assertRaises(Checked):
                cpu.main()
