"""Paired sex contrasts for adjacent waves and individual items (Figures S4–S9)."""

import numpy as np

import paper_tables
import reproduce as core


# Short English labels in questionnaire order, as in Table S1a.
SYMPTOMS = (
    "Headache",
    "Dizziness",
    "Loneliness",
    "Feeling down",
    "Excessive worry",
    "Muscle aches",
    "Insomnia or trouble falling asleep",
    "Numbness or tingling",
    "Feeling of something stuck in the throat",
    "Weakness in parts of the body",
    "Urge to hit or hurt others",
    "Early waking without falling back asleep",
    "Restless sleep or repeated waking",
    "Frequent arguments",
    "Screaming or throwing things",
    "Not wanting to live",
)


def series(panel):
    yield "Human survey", "observed", panel["human"][:, None]
    for model in core.MODELS:
        for condition in core.CONDITIONS:
            yield model, condition, panel[model.lower() + "_" + condition]


def restricted(weights, keep):
    """Use the same bootstrap draws, renormalized over complete cases for this item."""
    w = weights * keep
    total = w.sum(axis=1, keepdims=True)
    if np.any(total <= 0):
        raise ValueError("Empty sex group in the sample or an item resample.")
    return w / total


def contrasts(sources, groups, weights, keys):
    """Pair the LLM and survey differences within each draw before taking quantiles."""
    reference = None
    for model, condition, values in sources:
        f, m = (w @ values[mask] for w, mask in zip(weights, groups))
        difference = f - m
        observed = condition == "observed"
        if observed:
            reference = difference
        arrays = {
            "female": f,
            "male": m,
            "female_minus_male": difference,
            "model_minus_survey": difference - reference,
        }
        for j, key in enumerate(keys):
            row = dict(key, source=model, condition=condition)
            for label, data in arrays.items():
                for stat, value in core.summary(data[:, j]).items():
                    empty = observed and label == "model_minus_survey"
                    row[f"{label}_{stat}"] = "" if empty else value
            yield row


def build(panel, out):
    groups = (panel["sex"] == "Female", panel["sex"] == "Male")
    streams = np.random.SeedSequence(core.SEED).spawn(2)
    weights = [core.weights(panel["strata"][g], seed) for g, seed in zip(groups, streams)]
    changes = []
    for construct, ids in core.ITEMS.items():
        human, simulated = core.scores(panel, ids)
        sources = [("Human survey", "observed", np.diff(human, axis=1))]
        for model in core.MODELS:
            for condition in core.CONDITIONS:
                scores = simulated[model][condition].mean(axis=1)
                sources.append((model, condition, np.diff(scores, axis=1)))
        keys = [dict(construct=construct, first=a, last=b)
                for a, b in zip(core.YEARS, core.YEARS[1:])]
        changes.extend(contrasts(sources, groups, weights, keys))

    items = []
    for k, symptom in enumerate(SYMPTOMS):
        (construct,) = (g for g, ids in core.ITEMS.items() if len(ids) < 16 and k + 1 in ids)
        keep = np.isfinite(panel["human"][:, :, k]).all(axis=1)
        w = [restricted(base, keep[g]) for base, g in zip(weights, groups)]
        nf, nm = (int(keep[g].sum()) for g in groups)
        keys = [dict(item=f"S{k + 1:02d}", symptom=symptom, construct=construct,
                     n_female=nf, n_male=nm, wave=year) for year in core.YEARS]
        sources = []
        for model, condition, ratings in series(panel):
            single = np.where(keep[:, None, None], ratings[..., k].astype(float), 0.0)
            sources.append((model, condition, core.center(single).mean(axis=1)))
        items.extend(contrasts(sources, groups, w, keys))
    paper_tables.write(out / "SQ3_Changes.csv", changes)
    paper_tables.write(out / "SQ3_Items.csv", items)
