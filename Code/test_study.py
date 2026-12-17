"""Regression checks for the three study questions. No archived data required."""

from pathlib import Path
import tempfile
import unittest

import numpy as np

import paper_tables as tables
import panel_results
import reproduce
import run_study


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
