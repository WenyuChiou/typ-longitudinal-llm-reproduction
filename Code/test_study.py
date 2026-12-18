"""Regression checks for the three study questions. No archived data required."""

import hashlib
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

import numpy as np

import paper_tables as tables
import panel_results
import reproduce
import run_study
import sq3_details


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = reproduce.synthetic_panel()
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        panel_results.calculate(cls.panel, cls.root)

    def test_missing_item_is_removed_from_both_sources_for_all_waves(self):
        h, m = reproduce.scores(self.panel, reproduce.ITEMS["16-item index"])
        np.testing.assert_allclose(h[0], self.panel["human"][0, :, 1:].mean(axis=-1))
        for llm in reproduce.MODELS:
            for condition in reproduce.CONDITIONS:
                x = self.panel[f"{llm.lower()}_{condition}"][0]
                np.testing.assert_allclose(m[llm][condition][0], x[:, :, 1:].mean(axis=-1))

    def test_sq3_complete_items_and_paired_changes(self):
        items = tables.read(self.root / "Paper/SQ3_Items.csv")
        changes = tables.read(self.root / "Paper/SQ3_Changes.csv")
        self.assertEqual((len(items), len(changes)), (240, 50))
        female = self.panel["sex"] == "Female"
        keep = np.isfinite(self.panel["human"][:, :, 0]).all(axis=1)
        self.assertEqual(keep.sum(), len(female) - 1)
        for i, source in enumerate(("human", "qwen_current", "qwen_history")):
            x = self.panel[source][..., 0].astype(float)
            x = x - x.mean(axis=-1, keepdims=True)
            if x.ndim == 3:
                x = x.mean(axis=1)
            contrast = x[keep & female].mean(axis=0) - x[keep & ~female].mean(axis=0)
            for j in range(3):
                row = items[3 * i + j]
                self.assertEqual((row["item"], int(row["n_female"])), ("S01", 35))
                self.assertAlmostEqual(float(row["female_minus_male_estimate"]), contrast[j])
        human, model = reproduce.scores(self.panel, reproduce.ITEMS["16-item index"])
        error = model["Qwen"]["current"].mean(axis=1) - human
        expected = np.diff(error[female].mean(axis=0) - error[~female].mean(axis=0))
        for j in (0, 1):
            self.assertEqual(changes[j]["model_minus_survey_estimate"], "")
            self.assertAlmostEqual(float(changes[j + 2]["model_minus_survey_estimate"]), expected[j])

    def test_sq3_dtype_preserves_estimates_and_intervals(self):
        for dtype in (np.float16, np.float32):
            panel = {k: v if k in ("sex", "strata") else v.astype(dtype)
                     for k, v in self.panel.items()}
            reproduce.validate(panel)
            with tempfile.TemporaryDirectory() as temp:
                out = Path(temp)
                sq3_details.build(panel, out)
                for name in ("SQ3_Items.csv", "SQ3_Changes.csv"):
                    run_study.compare_csv(out / name, self.root / "Paper" / name)

    def test_standalone_sq3_rejects_modified_item_input_before_rendering(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = root / "SQ3/plot_sq3.py"
            data = root / "SQ3/data"
            data.mkdir(parents=True)
            shutil.copyfile(Path(__file__).parent / "SQ3/plot_sq3.py", script)
            pins = {}
            for name in ("SQ3_Changes.csv", "SQ3_Items.csv", "Table_S7_Sex_Contrasts.csv"):
                src = self.root / ("Tables" if name.startswith("Table_") else "Paper") / name
                shutil.copyfile(src, data / name)
                pins[f"Code/SQ3/data/{name}"] = hashlib.sha256(src.read_bytes()).hexdigest()
            (root / "aggregate_sha256.json").write_text(json.dumps(pins), encoding="utf-8")
            with (data / "SQ3_Items.csv").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "SQ3_Items.csv"):
                runpy.run_path(str(script))
            self.assertFalse((root / "SQ3/figures").exists())

    def test_deviation_and_ties(self):
        x = np.array([[1.0, 2.0, 3.0], [1 / 3, 1 / 3, 1 / 3]])
        np.testing.assert_array_equal(reproduce.center(x), [[-1, 0, 1], [0, 0, 0]])

    def test_mae_and_agreement_use_different_signs(self):
        change = (-2, -4, 1)
        self.assertEqual(tables.improvement("mae", change), (2, -1, 4))
        self.assertEqual(tables.improvement("agreement_pct", change), change)

    def test_paired_aggregate_uses_all_runs(self):
        h, m = reproduce.scores(self.panel, reproduce.ITEMS["16-item index"])
        h = h - h.mean(axis=-1, keepdims=True)
        results = tables.read(self.root / "Paper/Table_2.csv")
        self.assertEqual(len(results), 4)
        for r in results:
            for scenario in ("Current", "History"):
                x = m[r["model"]][scenario.lower()]
                x = x - x.mean(axis=-1, keepdims=True)
                if r["metric"] == "mae":
                    expected = np.abs(x - h[:, None, :]).mean()
                else:

                    def sign(v):
                        return np.sign(np.round(v, 10))

                    expected = (sign(x) == sign(h[:, None, :])).mean() * 100
                self.assertAlmostEqual(float(r[scenario]), expected)

    def test_sex_contrast_is_difference_of_centered_group_differences(self):
        h, m = reproduce.scores(self.panel, reproduce.ITEMS["16-item index"])
        female = self.panel["sex"] == "Female"

        def contrast(x):
            z = x - x.mean(axis=-1, keepdims=True)
            return z[female].mean(axis=0) - z[~female].mean(axis=0)

        results = tables.read(self.root / "Paper/Table_3.csv")
        self.assertEqual(len(results), 12)
        for row in results:
            x = m[row["source"]][row["condition"]]
            diff = contrast(x).mean(axis=0) - contrast(h)
            j = reproduce.YEARS.index(int(row["wave"]))
            self.assertAlmostEqual(float(row["estimate"]), diff[j])

    def test_study_inputs_are_required_for_empirical_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises((FileNotFoundError, ValueError)):
                run_study.approved_inputs(self.root, Path(tmp))

    def test_corrupt_inputs_and_nonfinite_values_fail(self):
        with self.assertRaises(ValueError):
            run_study.compare_json({"x": [float("nan")]}, {"x": [0.0]}, "case")
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp) / "a.csv"
            actual = Path(tmp) / "b.csv"
            ref.write_text("metric,value\nmae,0.21\n", encoding="utf-8")
            actual.write_text("metric,value\nmae,0.22\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                run_study.compare_csv(actual, ref)


if __name__ == "__main__":
    unittest.main()
