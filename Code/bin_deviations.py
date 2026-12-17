"""Rebuild Figure S1 cell counts locally from authorized, aligned item scores."""

import json
from pathlib import Path
import sys
import numpy as np
from reproduce import validate, scores, center, ITEMS, YEARS


def make_cells(panel):
    validate(panel)
    human, llm = scores(panel, ITEMS["16-item index"])
    x = center(human)
    ys = {model: center(values["current"]) for model, values in llm.items()}
    peak = max(np.max(np.abs(a)) for a in [x, *ys.values()])
    side = int(np.ceil(peak / 0.1))
    edges = 0.1 * (np.arange(-side, side + 2) - 0.5)
    hists = {}
    for model, y in ys.items():
        obs = np.broadcast_to(x[:, None, :], y.shape)
        for i, year in enumerate(YEARS):
            count = np.histogram2d(obs[:, :, i].ravel(), y[:, :, i].ravel(), bins=(edges, edges))[
                0
            ].astype(int)
            if count.sum() != len(human) * 3:
                raise ValueError("Missing observations in joint histogram.")
            hists[f"{model} {year}"] = count.tolist()
    return dict(edges=edges.tolist(), hists=hists)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python bin_deviations.py panel.npz new_counts.json")
    with np.load(sys.argv[1], allow_pickle=False) as f:
        output = make_cells(dict(f))
    with Path(sys.argv[2]).open("x", encoding="utf-8") as f:
        json.dump(output, f)
