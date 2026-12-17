"""Derive the distribution summaries for Figure 3 from authorized study arrays.

Usage: python summarize_violins.py panel.npz current_violins.json
No item scores, participant records or individual density samples are exported.
"""

import sys, json
from pathlib import Path
import numpy as np
from reproduce import ITEMS, YEARS, MODELS, validate, scores, center, weights, summary

GRID = np.linspace(-4.0, 4.0, 1601)
LABELS = ["Human survey", "Qwen 3.8 27B", "Gemma 4 12B"]


def profile(v):
    v = np.ravel(v)
    sd = float(np.std(v, ddof=1))
    # As in the earlier figure, truncate each curve at the observed limits.
    # A constant response is drawn as a symbol, with no artificial spread.
    spread = float(np.ptp(v))
    if spread < 1e-12:
        return {"sd": sd, "bandwidth": None, "curve": None}
    bw = max(sd * 0.25, 0.0125)
    val, counts = np.unique(v.round(12), return_counts=True)
    curve = np.exp(-0.5 * ((GRID[:, None] - val[None, :]) / bw) ** 2) @ counts
    curve[(GRID < val.min() - 1e-10) | (GRID > val.max() + 1e-10)] = 0.0
    curve /= curve.max()
    return {"sd": sd, "bandwidth": bw, "curve": np.round(curve, 7).tolist()}


def build(panel, reference="personal"):
    validate(panel)
    w = weights(panel["strata"])
    out = {
        "reference": reference,
        "labels": LABELS,
        "years": list(YEARS),
        "grid": np.round(GRID, 6).tolist(),
        "groups": list(ITEMS),
        "n": len(panel["human"]),
        "runs": 3,
        "records": [],
    }
    for measure, items in ITEMS.items():
        h, sim = scores(panel, items)
        series = [h[:, None, :]] + [sim[m]["current"] for m in MODELS]
        survey_ref = float(h.mean())
        for source, raw in enumerate(series):
            if reference == "personal":
                d = center(raw)
                np.testing.assert_allclose(d.sum(axis=2), 0.0, atol=2e-14)
                mean = w @ d.mean(axis=1)
            elif reference == "sample":
                # Common human survey reference over people and waves.
                d = raw - survey_ref
                mean = w @ raw.mean(axis=1) - (w @ h.mean(axis=1))[:, None]
            else:
                raise ValueError(reference)
            for j, year in enumerate(YEARS):
                z = d[:, :, j].ravel()
                row = {
                    "measure": measure,
                    "source": LABELS[source],
                    "year": year,
                    "n": h.shape[0],
                    "runs": raw.shape[1],
                    "grand_mean_human": survey_ref,
                    "mean_score": float(raw[:, :, j].mean()),
                    "zero_pct": float(100 * np.mean(np.abs(z) <= 1.0e-12)),
                    "outside_1": int(np.sum(np.abs(z) > 1.0 + 1e-12)),
                    "outside_1_5": int(np.sum(np.abs(z) > 1.5 + 1.0e-12)),
                    **summary(mean[:, j]),
                    **profile(z),
                }
                assert abs(row["estimate"] - z.mean()) < 1.0e-12
                out["records"].append(row)
    return out


if __name__ == "__main__":
    with np.load(sys.argv[1], allow_pickle=False) as f:
        out = build(dict(f))
    with Path(sys.argv[2]).open("x", encoding="utf-8") as stream:
        json.dump(out, stream, ensure_ascii=False)
