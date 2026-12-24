"""Two checks for the 16-item index, added after the main analysis with rules set in advance. Needs only Python and NumPy.

    python extra_checks.py --demo
    python extra_checks.py --input panel.npz --out extra_checks.csv

Input: the same panel.npz that reproduce.py uses. The file is only read.
Output: group-level numbers only. No model calls and no network access.

Check 1. Reliability of the survey scores, and the correlation between reported and
         simulated deviations from personal means under Current.
Check 2. The same accuracy measures when each participant is paired with the simulated
         answers of every other participant of the same recorded sex. This is the exact
         average over all such pairings, so no random shuffling is involved.

Scoring, runs, bootstrap strata, seed and number of draws follow reproduce.py.
"""

import argparse
import csv
from pathlib import Path

import numpy as np

SEED, DRAWS, TOL = 20261011, 2000, 1e-12
YEARS = (2005, 2007, 2009)
ITEMS = {
    "16-item index": tuple(range(1, 17)),
    "Somatization": (1, 2, 6, 8, 9, 10),
    "Sleep difficulties": (7, 12, 13),
    "Depressive symptoms": (3, 4, 5, 16),
    "Hostility": (11, 14, 15),
}


def load(path):
    with np.load(path, allow_pickle=False) as f:
        panel = dict(f)
    human = panel["human"]
    n = len(human)
    models = sorted(k[: -len("_current")] for k in panel if k.endswith("_current"))
    if human.shape != (n, 3, 16) or not models:
        raise SystemExit("Unexpected panel format. Expected human (N, 3, 16) and *_current arrays.")
    if set(panel["sex"]) != {"Female", "Male"} or panel["strata"].shape != (n,):
        raise SystemExit("Expected sex coded Female/Male and one stratum per participant.")
    for name in ["human"] + [m + "_current" for m in models]:
        x = panel[name].astype(float)
        if name != "human" and (x.shape != (n, 3, 3, 16) or np.isnan(x).any()):
            raise SystemExit(f"{name} must be complete, with shape (N, 3 runs, 3 waves, 16).")
        if np.nanmin(x) < 0 or np.nanmax(x) > 4:
            raise SystemExit(f"{name} must be recoded to 0-4 before use.")
    if np.isfinite(human).all(axis=1).sum(axis=1).min() < 13:
        raise SystemExit("Each participant needs at least 13 items answered at all three waves.")
    return panel, models


def deviations(panel, model):
    """Index deviations from personal means: human (N, 3) and simulated (N, 3 runs, 3)."""
    human = panel["human"].astype(float)
    valid = np.isfinite(human).all(axis=1)
    count = valid.sum(axis=1)
    h = np.where(valid[:, None], human, 0).sum(-1) / count[:, None]
    z = np.where(valid[:, None, None], panel[model + "_current"], 0).sum(-1) / count[:, None, None]
    out = []
    for x in (h, z):
        d = x - x.mean(-1, keepdims=True)
        d[np.abs(d) <= TOL] = 0
        out.append(d)
    return out


def weights(strata):
    """Row 0 is the sample. Other rows resample whole participants within strata."""
    n = len(strata)
    pools = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    rng = np.random.default_rng(SEED)
    w = np.empty((DRAWS + 1, n))
    w[0] = 1 / n
    for d in range(1, DRAWS + 1):
        pick = np.concatenate([rng.choice(p, len(p), replace=True) for p in pools])
        w[d] = np.bincount(pick, minlength=n) / n
    return w


def reliability(human, items):
    """Cronbach's alpha by wave, and reliability of within-person change (R_C).

    R_C = 1 - MS(residual) / MS(person x wave) in a person x wave x item design with
    fixed items (Cranford et al., 2006). Uses participants with every item at every wave.
    """
    x = human[:, :, np.asarray(items) - 1].astype(float)
    x = x[np.isfinite(x).all(axis=(1, 2))]
    n, t, k = x.shape
    alpha = [
        k / (k - 1) * (1 - x[:, j].var(0, ddof=1).sum() / x[:, j].sum(-1).var(ddof=1))
        for j in range(t)
    ]
    person_wave = x.mean(2) - x.mean((1, 2))[:, None] - x.mean((0, 2)) + x.mean()
    residual = (
        x
        - x.mean(2)[:, :, None]
        - x.mean(1)[:, None]
        - x.mean(0)[None]
        + x.mean((1, 2))[:, None, None]
        + x.mean((0, 2))[None, :, None]
        + x.mean((0, 1))[None, None]
        - x.mean()
    )
    ms_pw = k * (person_wave**2).sum() / ((n - 1) * (t - 1))
    ms_res = (residual**2).sum() / ((n - 1) * (t - 1) * (k - 1))
    return alpha, 1 - ms_res / ms_pw, n


def pair_tables(h, z):
    """Entry [i, j] pairs person i's reports with person j's simulation."""
    n, runs, waves = z.shape
    error, agree, both = (np.zeros((n, n)) for _ in range(3))
    for r in range(runs):
        for t in range(waves):
            a, b = h[:, t][:, None], z[:, r, t][None]
            error += np.abs(a - b)
            agree += np.sign(a) == np.sign(b)
            both += (a > 0) & (b > 0)
    cells = runs * waves
    return error / cells, 100 * agree / cells, 100 * both / runs


def pairings(table, sex, w):
    """Weighted means for each person's own simulation and for same-sex others."""
    own, other = w @ np.diag(table), np.zeros(len(w))
    for s in ("Female", "Male"):
        m = sex == s
        v, block = w[:, m], table[np.ix_(m, m)]
        # Average over the other people of that sex, never the same person.
        mean = (v @ block.T - v * np.diag(block)) / (v.sum(1, keepdims=True) - v)
        other += (v * mean).sum(1)
    return np.array([own, other])


def compare(h, z, sex, w):
    error, agree, both = pair_tables(h, z)
    correlation = np.zeros((2, len(w)))
    for r in range(z.shape[1]):
        spread = np.sqrt((w @ (h**2).sum(1)) * (w @ (z[:, r] ** 2).sum(1)))
        correlation += pairings(h @ z[:, r].T, sex, w) / spread / z.shape[1]
    return {
        "Mean absolute error": pairings(error, sex, w),
        "Category agreement (%)": pairings(agree, sex, w),
        "Greater-distress occasions identified (%)": pairings(both, sex, w) / (w @ (h > 0).sum(1)),
        "Correlation of deviations": correlation,
    }


def interval(x):
    return (x[0], *np.quantile(x[1:], [0.025, 0.975]))


def demo_panel(n=240, signal=0.0, seed=3):
    """Invented ratings. signal is the share of true change that the simulation follows."""
    rng = np.random.default_rng(seed)
    base, change = rng.normal(1, 0.6, (n, 1, 1)), rng.normal(0, 0.6, (n, 3, 1))
    rate = lambda x: np.clip(np.rint(x), 0, 4)
    panel = {
        "human": rate(base + change + rng.normal(0, 0.6, (n, 3, 16))),
        "sex": np.tile(["Female", "Male"], n // 2),
        "strata": np.arange(n) % 3,
    }
    for name in ("qwen", "ministral"):
        own = rng.normal(0, 0.6, (n, 3, 1))
        mix = signal * change + np.sqrt(1 - signal**2) * own
        panel[name + "_current"] = rate(
            base[:, None] + mix[:, None] + rng.normal(0, 0.6, (n, 3, 3, 16))
        )
    return panel, ["ministral", "qwen"]


def run(panel, models):
    rows = []
    print(f"\nParticipants: {len(panel['human'])}   LLMs found: {', '.join(models)}")
    print("\nCheck 1a. Reliability of the survey scores")
    print(f"{'Measure':22}" + "".join(f"alpha {y}  " for y in YEARS) + "within-person change   n")
    for name, items in ITEMS.items():
        alpha, change, n = reliability(panel["human"], items)
        print(f"{name:22}" + "".join(f"{a:<12.3f}" for a in alpha) + f"{change:<23.3f}{n}")
        labels = [f"Cronbach alpha {y}" for y in YEARS] + ["Reliability of within-person change"]
        for label, value in zip(labels, [*alpha, change]):
            rows.append(dict(source="survey", measure=name, statistic=label, estimate=value))
    w = weights(panel["strata"])
    print("\nChecks 1b and 2. 16-item index, Current, three-run average [95% CI]")
    print("Difference = same person minus other people. For error, below zero is better.")
    print("For the other three measures, above zero is better.")
    for model in models:
        h, z = deviations(panel, model)
        print(f"\n{model}")
        for name, (own, other) in compare(h, z, panel["sex"], w).items():
            print(f"  {name}")
            for label, values in (
                ("same person", own),
                ("other people, same sex", other),
                ("difference", own - other),
            ):
                est, low, high = interval(values)
                print(f"    {label:24}{est:9.4f}  [{low:.4f}, {high:.4f}]")
                rows.append(
                    dict(source=model, measure="16-item index", statistic=f"{name}: {label}",
                         estimate=est, ci_low=low, ci_high=high)
                )
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="Use invented data to test the script.")
    mode.add_argument("--input", type=Path, help="Path to panel.npz.")
    ap.add_argument("--out", type=Path, help="New CSV file for the results.")
    args = ap.parse_args()
    if args.out and args.out.exists():
        ap.error("The output file already exists. Choose a new name.")
    if args.demo:
        print("INVENTED DATA. These numbers mean nothing.")
        rows = run(*demo_panel())
    else:
        rows = run(*load(args.input))
    if args.out:
        with args.out.open("x", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, ["source", "measure", "statistic", "estimate", "ci_low", "ci_high"])
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()
