from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from analysis import GROUPS
from plot_figures import GRID, MODELS, OBS, PERIODS, YEARS, level_densities, render_history_rows
from run import demo


class PlotInputsTests(unittest.TestCase):
    def setUp(self):
        self.human, self.model, self.weights, self.band = demo()
        self.files = TemporaryDirectory()
        self.addCleanup(self.files.cleanup)
        self.path = Path(self.files.name) / "synthetic.npz"
        np.savez(
            self.path, human=self.human, generated=self.model,
            weights=self.weights, band=self.band,
        )
        self.summary = {}
        for group, positions in GROUPS.items():
            for year, label in enumerate(YEARS):
                for source, name in enumerate(OBS):
                    items = np.array(positions) - 1
                    h = self.human[:, :, items]
                    mask = np.isfinite(h).all(axis=1)
                    selected = mask.any(axis=-1)
                    persons = []
                    for person in np.flatnonzero(selected):
                        keep = items[mask[person]]
                        if source == 0:
                            mean = self.human[person, year, keep].mean()
                        else:
                            mean = self.model[source-1, 1, :, person, year, keep].mean()
                        persons.append(mean)
                    self.summary[group, name, "level", label] = {
                        "mean": np.mean(persons), "sd": np.std(persons, ddof=1)
                    }

    def test_score_distributions_match_synthetic_summaries(self):
        shapes = level_densities(self.path, self.summary)
        self.assertEqual(len(shapes), 45)
        for curve in shapes.values():
            data = curve["density"]
            self.assertEqual(data.shape, GRID.shape)
            self.assertTrue(np.isfinite(data).all())
            self.assertTrue(np.all((data >= 0) & (data <= 1)))

    def test_distributions_reject_a_different_summary(self):
        self.summary["16-item index", OBS[0], "level", "2005"]["mean"] += 0.1
        with self.assertRaisesRegex(AssertionError, "Array score summary disagrees"):
            level_densities(self.path, self.summary)

    def test_history_plot_rejects_missing_or_duplicate_estimates(self):
        rows = []
        for group in GROUPS:
            for model in MODELS:
                for outcome, periods in (
                    ("level", YEARS), ("group_change", PERIODS),
                    ("person_change", PERIODS), ("direction", PERIODS),
                ):
                    for period in periods:
                        rows.append({
                            "group": group, "model": model, "outcome": outcome,
                            "assessment_or_interval": period, "effect": "3",
                            "effect_ci_low": "-1", "effect_ci_high": "5",
                            "current_gap": "", "history_gap": "",
                        })
        self.assertEqual(render_history_rows(rows)[0]["effect"], (3, -1, 5))
        with self.assertRaisesRegex(ValueError, "Duplicate estimates"):
            render_history_rows(rows + rows[:1])
        with self.assertRaisesRegex(ValueError, "must cover each"):
            render_history_rows(rows[:-1] + [dict(rows[-1], outcome="typo")])


if __name__ == "__main__":
    unittest.main()
