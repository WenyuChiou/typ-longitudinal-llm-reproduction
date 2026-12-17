from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from analysis import analyze
from check_reference import read_unique
from run import contrast_class, demo, load_arrays, repetition_summary, validate


class SensitivityTests(unittest.TestCase):
    def test_rejects_broken_first_wave_pairing(self):
        human, generated, weights, band = demo()
        generated[0, 1, 0, 0, 0, 0] = (generated[0, 0, 0, 0, 0, 0] + 1) % 5
        with self.assertRaisesRegex(ValueError, "first-wave"):
            validate(human, generated, weights, band)

    def test_preserves_absolute_errors_before_averaging_repetitions(self):
        people = 4
        human = np.full((people, 3, 16), 2.0)
        generated = np.full((2, 2, 3, people, 3, 16), 2.0)
        generated[:, 0, 0, :, 1] = 1
        generated[:, 0, 1, :, 1] = 3
        weights = np.ones((4, people), dtype=int)
        validate(human, generated, weights, 0.2)
        rows = analyze(human, generated, weights, 0.2)
        self.assertEqual(len({tuple(r[k] for k in (
            "group", "subset", "model", "condition", "metric", "period"
        )) for r in rows}), len(rows))
        row, = [r for r in rows if (r["group"], r["subset"], r["model"], r["condition"],
                                   r["metric"], r["period"]) ==
                ("16-item index", "R1+R2", "Qwen 3.8 27B", "Current", "group_absolute_error", "2007")]
        self.assertAlmostEqual(row["estimate"], 1.0)
        self.assertAlmostEqual(row["lower"], 1.0)
        self.assertEqual(row["n_people"], people)
        self.assertTrue(list(repetition_summary(rows, 3)))

    def test_unavailable_group_is_undefined(self):
        human, generated, weights, band = demo()
        human[0, 0, 15] = 2
        human[:, :, [10, 13, 14]] = np.nan
        validate(human, generated, weights, band)
        rows = analyze(human, generated, weights, band)
        omitted_group = [r for r in rows if r["group"] == "Hostility"]
        self.assertTrue(omitted_group)
        self.assertTrue(all(r["estimate"] is None and r["n_people"] == 0 for r in omitted_group))
        summaries = list(repetition_summary(rows, 3))
        self.assertTrue(any(r["group"] == "Hostility" and r["full_ci_class"] == "undefined"
                            for r in summaries))

    def test_npz_loader_rejects_complex_scores(self):
        human, generated, weights, band = demo()
        with TemporaryDirectory() as directory:
            data = Path(directory) / "input.npz"
            np.savez(data, human=human + 1j, generated=generated, weights=weights, band=band)
            with self.assertRaisesRegex(ValueError, "human must contain real"):
                load_arrays(data)

    def test_reference_loader_rejects_duplicate_keys(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "reference.csv"
            source.write_text("group,model,year,mae\nA,B,2005,1\nA,B,2005,2\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate reference row"):
                read_unique(source, ("group", "model", "year"))

    def test_zero_boundary_is_uncertain(self):
        self.assertEqual(contrast_class(-0.2, 0.0), "includes zero")
        self.assertEqual(contrast_class(0.01, 0.02), "above zero")
        self.assertEqual(contrast_class(-0.02, -0.01), "below zero")
        self.assertEqual(contrast_class(None, None), "undefined")


if __name__ == "__main__":
    unittest.main()
