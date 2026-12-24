"""Regression checks for the three study questions. No archived data required."""

import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import numpy as np

import extra_checks
import paper_tables as tables
import reproduce
import run_study
import sq3_details

INDEX = "16-item index"


def centered(x):
    return x - x.mean(axis=-1, keepdims=True)


def sign(x):
    return np.sign(np.round(x, 10))


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = reproduce.synthetic_panel()
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        with contextlib.redirect_stdout(io.StringIO()):
            run_study.calculate(cls.panel, cls.root)
        cls.human, cls.models = reproduce.scores(cls.panel, reproduce.ITEMS[INDEX])

    def read(self, name):
        return tables.read(self.root / name)

    def test_models_are_those_in_the_article(self):
        self.assertEqual(reproduce.MODELS, ("Qwen", "Ministral"))
        for path in sorted(self.root.rglob("*.csv")):
            for row in tables.read(path):
                named = row.get("model") or row.get("source") or "Qwen"
                self.assertIn(
                    named.lower(), ("human survey", "survey", "qwen", "ministral"), path.name
                )

    def test_missing_item_is_removed_from_both_sources_for_all_waves(self):
        np.testing.assert_allclose(self.human[0], self.panel["human"][0, :, 1:].mean(axis=-1))
        for llm in reproduce.MODELS:
            for condition in reproduce.CONDITIONS:
                x = self.panel[f"{llm.lower()}_{condition}"][0]
                np.testing.assert_allclose(
                    self.models[llm][condition][0], x[:, :, 1:].mean(axis=-1)
                )

    def test_deviation_and_ties(self):
        x = np.array([[1.0, 2.0, 3.0], [1 / 3, 1 / 3, 1 / 3]])
        np.testing.assert_array_equal(reproduce.center(x), [[-1, 0, 1], [0, 0, 0]])

    def test_mae_and_agreement_use_different_signs(self):
        change = (-2, -4, 1)
        self.assertEqual(tables.improvement("mae", change), (2, -1, 4))
        self.assertEqual(tables.improvement("agreement_pct", change), change)

    def accuracy(self, llm, condition, waves):
        x = centered(self.models[llm][condition])[:, :, waves]
        h = centered(self.human)[:, None, waves]
        return np.abs(x - h).mean(), 100 * (sign(x) == sign(h)).mean()

    def test_paired_aggregate_uses_all_runs(self):
        results = [
            r
            for r in self.read("Paper/SQ2_Estimates.csv")
            if r["measure"] == INDEX and r["metric"] != "nse"
        ]
        self.assertEqual(len(results), 4)
        for row in results:
            for condition in ("Current", "History"):
                mae, agreement = self.accuracy(row["model"], condition.lower(), [0, 1, 2])
                expected = mae if row["metric"] == "mae" else agreement
                self.assertAlmostEqual(float(row[condition]), expected)

    def test_table_2_covers_2007_and_2009_only(self):
        results = self.read("Paper/Table_2.csv")
        self.assertEqual([r["model"] for r in results], list(reproduce.MODELS))
        for row in results:
            for condition in reproduce.CONDITIONS:
                mae, agreement = self.accuracy(row["model"], condition, [1, 2])
                self.assertAlmostEqual(float(row[f"mae_{condition}"]), mae)
                self.assertAlmostEqual(float(row[f"agreement_pct_{condition}"]), agreement)

    def test_later_waves_exclude_2005_but_keep_the_three_wave_mean(self):
        rows = [r for r in self.read("Tables/Table_S6a_Later_Waves.csv") if r["measure"] == INDEX]
        self.assertEqual(len(rows), 8)
        waves = {"2007": [1], "2009": [2], "2007 and 2009": [1, 2], "All three waves": [0, 1, 2]}
        for row in rows:
            for condition in reproduce.CONDITIONS:
                mae, agreement = self.accuracy(row["model"], condition, waves[row["waves"]])
                self.assertAlmostEqual(float(row[f"mae_{condition}"]), mae)
                self.assertAlmostEqual(float(row[f"agreement_pct_{condition}"]), agreement)
            gain = float(row["mae_current"]) - float(row["mae_history"])
            self.assertAlmostEqual(float(row["mae_reduction"]), gain)

    def test_later_waves_average_the_three_runs(self):
        pooled = {
            (r["measure"], r["model"]): r
            for r in self.read("Tables/Table_S6a_Later_Waves.csv")
            if r["waves"] == "2007 and 2009"
        }
        by_run = self.read("Tables/Table_S6b_Later_Waves_by_Run.csv")
        self.assertEqual(len(by_run), 60)
        for (measure, model), row in pooled.items():
            for condition in reproduce.CONDITIONS:
                runs = [
                    float(r["mae"])
                    for r in by_run
                    if (r["measure"], r["model"], r["condition"].lower())
                    == (measure, model, condition)
                ]
                self.assertEqual(len(runs), 3)
                self.assertAlmostEqual(np.mean(runs), float(row[f"mae_{condition}"]))

    def test_sex_contrast_is_difference_of_centered_group_differences(self):
        female = self.panel["sex"] == "Female"

        def contrast(x):
            z = centered(x)
            return z[female].mean(axis=0) - z[~female].mean(axis=0)

        results = self.read("Paper/Table_3.csv")
        self.assertEqual(len(results), 12)
        for row in results:
            x = self.models[row["source"]][row["condition"]]
            diff = contrast(x).mean(axis=0) - contrast(self.human)
            j = reproduce.YEARS.index(int(row["wave"]))
            self.assertAlmostEqual(float(row["estimate"]), diff[j])

    def test_sq3_complete_items_and_paired_changes(self):
        items = self.read("Paper/SQ3_Items.csv")
        changes = self.read("Paper/SQ3_Changes.csv")
        self.assertEqual((len(items), len(changes)), (240, 50))
        female = self.panel["sex"] == "Female"
        keep = np.isfinite(self.panel["human"][:, :, 0]).all(axis=1)
        self.assertEqual(keep.sum(), len(female) - 1)
        for i, source in enumerate(("human", "qwen_current", "qwen_history")):
            x = centered(self.panel[source][..., 0].astype(float))
            if x.ndim == 3:
                x = x.mean(axis=1)
            contrast = x[keep & female].mean(axis=0) - x[keep & ~female].mean(axis=0)
            for j in range(3):
                row = items[3 * i + j]
                self.assertEqual((row["item"], int(row["n_female"])), ("S01", 35))
                self.assertAlmostEqual(float(row["female_minus_male_estimate"]), contrast[j])
        error = self.models["Qwen"]["current"].mean(axis=1) - self.human
        expected = np.diff(error[female].mean(axis=0) - error[~female].mean(axis=0))
        for j in (0, 1):
            self.assertEqual(changes[j]["model_minus_survey_estimate"], "")
            self.assertAlmostEqual(
                float(changes[j + 2]["model_minus_survey_estimate"]), expected[j]
            )

    def test_sq3_dtype_preserves_estimates_and_intervals(self):
        for dtype in (np.float16, np.float32):
            panel = {
                k: v if k in ("sex", "strata") else v.astype(dtype) for k, v in self.panel.items()
            }
            reproduce.validate(panel)
            with tempfile.TemporaryDirectory() as temp:
                sq3_details.build(panel, Path(temp))
                for name in ("SQ3_Items.csv", "SQ3_Changes.csv"):
                    actual = tables.read(Path(temp) / name)
                    expected = self.read(f"Paper/{name}")
                    self.assertEqual(len(actual), len(expected))
                    for a, b in zip(actual, expected):
                        self.assertEqual(a.keys(), b.keys())
                        for key in b:
                            try:
                                self.assertAlmostEqual(float(a[key]), float(b[key]), places=10)
                            except ValueError:
                                self.assertEqual(a[key], b[key])


class ExtraCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = reproduce.synthetic_panel()
        cls.w = extra_checks.weights(cls.panel["strata"])
        cls.h, cls.z = extra_checks.deviations(cls.panel, "ministral")
        cls.result = extra_checks.compare(cls.h, cls.z, cls.panel["sex"], cls.w)

    def test_same_draws_and_same_person_results_as_the_main_analysis(self):
        np.testing.assert_array_equal(self.w, reproduce.weights(self.panel["strata"]))
        results = reproduce.calculate(self.panel)
        keys = dict(construct=INDEX, model="Ministral", condition="current")
        for name, table, metric in (
            ("Mean absolute error", "continuous", "mae"),
            ("Category agreement (%)", "reference", "agreement_pct"),
        ):
            row = next(
                r
                for r in results[table]
                if r["metric"] == metric
                and r.get("group", "Overall") == "Overall"
                and all(r[k] == v for k, v in keys.items())
            )
            np.testing.assert_allclose(
                extra_checks.interval(self.result[name][0]),
                [row["estimate"], row["ci_low"], row["ci_high"]],
                atol=1e-10,
            )

    def test_other_people_are_same_sex_and_never_the_same_person(self):
        h, z, sex = self.h, self.z, self.panel["sex"]
        error, hit, found, correlation = [], [], [], []
        for i in range(len(h)):
            others = [j for j in range(len(h)) if j != i and sex[j] == sex[i]]
            error.append(np.abs(z[others] - h[i]).mean())
            hit.append(100 * (np.sign(z[others]) == np.sign(h[i])).mean())
            found.append(100 * ((z[others] > 0) & (h[i] > 0)).sum(-1).mean())
            correlation.append((z[others] * h[i]).sum(-1).mean(0))
        spread = np.sqrt((h**2).sum() * (z**2).sum(axis=(0, 2)))
        expected = {
            "Mean absolute error": np.mean(error),
            "Category agreement (%)": np.mean(hit),
            "Greater-distress occasions identified (%)": np.sum(found) / (h > 0).sum(),
            "Correlation of deviations": (np.sum(correlation, axis=0) / spread).mean(),
        }
        for name, value in expected.items():
            self.assertAlmostEqual(self.result[name][1][0], value)

    def test_reliability_matches_alpha_of_centered_items(self):
        x = np.random.default_rng(1).integers(0, 5, (80, 3, 6)) + np.random.default_rng(2).normal(
            0, 1, (80, 3, 1)
        )
        _, change, n = extra_checks.reliability(x, range(1, 7))
        flat = x - x.mean(axis=1, keepdims=True)
        flat = (flat - flat.mean(axis=0)).reshape(-1, 6)
        cov = flat.T @ flat
        self.assertEqual(n, 80)
        self.assertAlmostEqual(change, 6 / 5 * (1 - np.trace(cov) / cov.sum()))


if __name__ == "__main__":
    unittest.main()
