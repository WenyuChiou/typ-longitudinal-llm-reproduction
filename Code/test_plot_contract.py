"""Regression checks for figure exports and aggregate input validation."""
import ast
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


PLOTS = Path(__file__).resolve().parents[1] / "Plotting" / "code"


class PlotContract(unittest.TestCase):
    def test_supplement_only_exports_s5(self):
        # The supplement must never overwrite the main Figure 8.
        module = ast.parse((PLOTS / "supplement_changes.py").read_text("utf-8"))
        exports = [node.args[0] for node in ast.walk(module)
                   if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                   and node.func.id == "export"]
        self.assertEqual(len(exports), 1)
        self.assertIsInstance(exports[0], ast.Constant)
        self.assertEqual(exports[0].value, "Figure_S5")

    def test_change_check_requires_original_and_centered(self):
        # Even consistent numbers are invalid if a scale was mislabeled.
        pairs = [("Human survey", "observed")] + [
            (m, c) for m in ("Qwen", "Ministral") for c in ("current", "history")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            script = root / "check_sex_changes.py"
            shutil.copyfile(PLOTS / script.name, script)
            common = ["construct", "source", "condition"]
            with (root / "data" / "SQ3_Changes.csv").open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(common + ["first", "last", "female_estimate",
                                         "male_estimate", "female_minus_male_estimate"])
                for pair in pairs:
                    for start in (2005, 2007):
                        writer.writerow(["Depressive symptoms", *pair, start, start + 2, 0, 0, 0])
            for scale in ("original", "unexpected"):
                with (root / "data" / "Table_S7_Sex_Contrasts.csv").open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(common + ["metric", "scale", "wave", "estimate"])
                    for pair in pairs:
                        for label in ("centered", scale):
                            for year in (2005, 2007, 2009):
                                writer.writerow(["Depressive symptoms", *pair, "female_minus_male",
                                                 label, year, 0])
                result = subprocess.run([sys.executable, str(script)], capture_output=True,
                                        text=True, timeout=20)
                if scale == "original":
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("original or centered", result.stderr)
