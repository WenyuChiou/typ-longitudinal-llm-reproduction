from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from export_primary import demo, load, run
from primary_analysis import stratified_counts, analyze, validate


class PrimaryAnalysisTests(unittest.TestCase):

    def test_direction_at_exact_band_boundary_is_stable(self):
        human = np.zeros((4, 3, 16), dtype=np.uint8)
        human[:, 0, [6, 11]] = 1
        human[:, 1, [6, 11, 12]] = 1
        generated = np.zeros((2, 2, 3, 4, 3, 16), dtype=np.uint8)
        weights = np.ones((8, 4), dtype=int)
        primary, _ = analyze(human, generated, weights, 1 / 3)
        rows = [
            row for row in primary
            if row["group"] == "Sleep difficulties"
            and row["metric"] == "direction_agreement_pct"
            and row["period"] == "2005-2007"
        ]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["estimate"] == 100 for row in rows))


    def test_entirely_unavailable_symptom_group_is_undefined(self):
        human = np.ones((4, 3, 16))
        human[:, :, [6, 11, 12]] = np.nan
        generated = np.ones((2, 2, 3, 4, 3, 16))
        weights = np.ones((8, 4), dtype=int)
        primary, contrasts = analyze(human, generated, weights, .2)
        unavailable = [row for row in primary + contrasts if row["group"] == "Sleep difficulties"]
        self.assertTrue(unavailable)
        for row in unavailable:
            self.assertEqual(row["n_people"], 0)
            self.assertEqual(row["n_bootstrap_defined"], 0)
            for field in ("estimate", "lower", "upper"):
                self.assertIsNone(row[field])


    def test_stratified_counts_preserve_group_sizes_and_seed(self):
        strata = np.array([1, 2, 1, 1, 3, 3])
        first = stratified_counts(strata, draws=10)
        np.testing.assert_array_equal(first, stratified_counts(strata, draws=10))
        np.testing.assert_array_equal(first[:, strata == 1].sum(axis=1), 3)
        np.testing.assert_array_equal(first[:, strata == 2].sum(axis=1), 1)
        np.testing.assert_array_equal(first[:, strata == 3].sum(axis=1), 2)

    def row(self, rows, **query):
        found = [row for row in rows if all(row[key] == value for key, value in query.items())]
        self.assertEqual(len(found), 1, query)
        return found[0]

    def fixture(self):
        people = 4
        human = np.full((people, 3, 16), 2.0)
        generated = np.full((2, 2, 3, people, 3, 16), 2.0)
        weights = np.tile(np.ones(people, dtype=int), (4, 1))
        return human, generated, weights, 0.2

    def test_absolute_error_precedes_repeat_average(self):
        human, generated, weights, band = self.fixture()
        generated[0, :, 0, :, 1, 0] = 1
        generated[0, :, 1, :, 1, 0] = 3
        primary, _ = analyze(human, generated, weights, band)
        row = self.row(
            primary,
            group="16-item index",
            model="Qwen 3.8 27B",
            condition="Current",
            metric="group_mean_absolute_error",
            period="2007",
        )
        self.assertAlmostEqual(row["estimate"], 1 / 24)
        signed = self.row(
            primary,
            group="16-item index",
            model="Qwen 3.8 27B",
            condition="Current",
            metric="group_mean_signed_bias",
            period="2007",
        )
        self.assertAlmostEqual(signed["estimate"], 0.0)

    def test_history_effect_signs_and_shared_first_wave(self):
        human, generated, weights, band = self.fixture()
        generated[:, :, :, :, 1:] = 3
        generated[0, 1, :, :, 1:] = 2
        _, contrasts = analyze(human, generated, weights, band)
        improved = self.row(
            contrasts,
            group="16-item index",
            model="Qwen 3.8 27B",
            metric="group_mean_error_reduction",
            period="2007",
        )
        self.assertAlmostEqual(improved["estimate"], 1.0)
        shared = self.row(
            contrasts,
            group="16-item index",
            model="Qwen 3.8 27B",
            metric="group_mean_error_reduction",
            period="2005",
        )
        self.assertEqual(shared["estimate"], 0.0)

    def test_negative_effects_mean_history_is_worse(self):
        human, generated, weights, band = self.fixture()
        generated[0, 1, :, :, 1:] = 3
        _, contrasts = analyze(human, generated, weights, band)
        error = self.row(
            contrasts,
            group="16-item index",
            model="Qwen 3.8 27B",
            metric="individual_score_error_reduction",
            period="2007",
        )
        direction = self.row(
            contrasts,
            group="16-item index",
            model="Qwen 3.8 27B",
            metric="direction_agreement_gain_pp",
            period="2005-2007",
        )
        self.assertEqual(error["estimate"], -1.0)
        self.assertEqual(direction["estimate"], -100.0)

    def test_adjacent_change_and_direction_are_person_paired(self):
        human, generated, weights, band = self.fixture()
        human[:2, 1] = 3
        human[2:, 1] = 1
        generated[:, :, :, :2, 1] = 3
        generated[:, :, :, 2:, 1] = 1
        primary, _ = analyze(human, generated, weights, band)
        mae = self.row(
            primary,
            group="16-item index",
            model="Qwen 3.8 27B",
            condition="History",
            metric="individual_change_mae",
            period="2005-2007",
        )
        direction = self.row(
            primary,
            group="16-item index",
            model="Qwen 3.8 27B",
            condition="History",
            metric="direction_agreement_pct",
            period="2005-2007",
        )
        self.assertEqual(mae["estimate"], 0.0)
        self.assertEqual(direction["estimate"], 100.0)

    def test_rejects_different_first_wave_responses(self):
        arrays = list(demo())
        arrays[1][0, 1, 0, 0, 0, 0] = (arrays[1][0, 0, 0, 0, 0, 0] + 1) % 5
        with self.assertRaisesRegex(ValueError, "share first-wave"):
            validate(*arrays)

    def test_optional_weights_produce_point_estimates_only(self):
        human, generated, _, band = demo()
        primary, contrasts = analyze(human, generated, None, band)
        self.assertTrue(primary and contrasts)
        self.assertTrue(all(row["lower"] is None for row in primary + contrasts))

    def test_empty_subgroup_bootstrap_draw_is_undefined(self):
        human, generated, weights, band = self.fixture()
        human[0, :, [6, 11, 12]] = np.nan
        weights[0] = (4, 0, 0, 0)
        primary, _ = analyze(human, generated, weights, band)
        row = self.row(
            primary,
            group="Sleep difficulties",
            metric="human_group_mean",
            period="2005",
        )
        self.assertEqual(row["n_bootstrap_defined"], 3)

    def test_cli_contract_and_metadata(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "out"
            metadata = run(demo(), output, {"input_type": "synthetic"})
            self.assertEqual(metadata["new_model_requests"], 0)
            self.assertEqual(metadata["primary_rows"], 565)
            self.assertEqual(metadata["history_contrast_rows"], 120)
            self.assertTrue((output / "primary_estimates.csv").is_file())
            self.assertTrue((output / "history_contrasts.csv").is_file())

    def test_npz_loader_rejects_extra_arrays(self):
        human, generated, weights, band = demo()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "scores.npz"
            np.savez(path, human=human, generated=generated, weights=weights, band=band, raw=np.ones(1))
            with self.assertRaisesRegex(ValueError, "must contain"):
                load(path)


if __name__ == "__main__":
    unittest.main()
