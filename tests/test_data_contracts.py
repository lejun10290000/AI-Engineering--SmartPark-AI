import importlib.util
import os
import unittest

import nbformat
import pandas as pd

from scripts.verify_public_evidence import ROOT, verify


def notebook(n):
    return nbformat.read(next((ROOT / "notebooks").glob(f"week{n}*.ipynb")), as_version=4)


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
            if week in (5, 6):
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
