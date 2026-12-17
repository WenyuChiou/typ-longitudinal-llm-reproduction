"""Run with python -B test_eligibility.py in the Code directory."""

import unittest
import numpy as np
import reproduce as core


class PanelEligibility(unittest.TestCase):
    def test_common_items(self):
        for n in [16, 15, 13, 12]:
            with self.subTest(common_items=n):
                panel = core.synthetic_panel()
                panel["human"][0, :, :] = 1
                for i in range(16 - n):
                    panel["human"][0, i % 3, i] = np.nan
                if n >= 13:
                    core.validate(panel)
                else:
                    with self.assertRaisesRegex(ValueError, "at least 13"):
                        core.validate(panel)

    def test_shared_first_wave(self):
        panel = core.synthetic_panel()
        key = core.MODELS[0].lower() + "_history"
        panel[key][0, 0, 0, 0] = (panel[key][0, 0, 0, 0] + 1) % 5
        with self.assertRaisesRegex(ValueError, "share the first wave"):
            core.validate(panel)


if __name__ == "__main__":
    unittest.main()
