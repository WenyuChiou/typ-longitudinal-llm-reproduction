"""Primary SQ1-SQ3 estimates from locally authorized scored item arrays.

This module performs no model calls and contains no study data.  It accepts the
same array layout as the sensitivity release and keeps each saved generation
separate until absolute errors have been calculated.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


GROUPS = {
    "16-item index": tuple(range(16)),
    "Somatization": (0, 1, 5, 7, 8, 9),
    "Sleep difficulties": (6, 11, 12),
    "Depressive symptoms": (2, 3, 4, 15),
    "Hostility": (10, 13, 14),
}
MODELS = ("Qwen 3.8 27B", "Gemma 4 12B")
CONDITIONS = ("Current", "History")
YEARS = ("2005", "2007", "2009")
PERIODS = ("2005-2007", "2007-2009")


@dataclass(frozen=True)
class GroupScores:
    human: np.ndarray  # people, waves
    generated: np.ndarray  # models, conditions, repetitions, people, waves
    eligible: np.ndarray  # people
    human_change: np.ndarray  # people, intervals
    generated_change: np.ndarray  # models, conditions, repetitions, people, intervals


def validate(human, generated, weights, band):
    """Validate the public numeric-array contract without reading other files."""
    if human.ndim != 3 or human.shape[1:] != (3, 16) or human.shape[0] < 2:
        raise ValueError("human must have shape (people >= 2, 3, 16)")
    people = human.shape[0]
    if (
        generated.ndim != 6
        or generated.shape[:2] != (2, 2)
        or generated.shape[2] < 3
        or generated.shape[3:] != (people, 3, 16)
    ):
        raise ValueError(
            "generated must have shape (2, 2, repetitions >= 3, people, 3, 16)"
        )
    human_values = human[np.isfinite(human)]
    if np.isinf(human).any() or np.any(
        (human_values < 0) | (human_values > 4) | (human_values % 1 != 0)
    ):
        raise ValueError("human scores must be integers from 0 to 4 or NaN")
    if not np.isfinite(generated).all() or np.any(
        (generated < 0) | (generated > 4) | (generated % 1 != 0)
    ):
        raise ValueError("generated scores must be finite integers from 0 to 4")
    common = np.isfinite(human).all(axis=1)
    if np.any(common.sum(axis=1) < 13):
        raise ValueError("each participant must have at least 13 items common to all waves")
    if not np.array_equal(generated[:, 0, :, :, 0], generated[:, 1, :, :, 0]):
        raise ValueError("Current and History must share first-wave responses")
    if not np.isfinite(band) or not 0 < band <= 4:
        raise ValueError("band must be a finite positive score distance up to 4")
    if weights is not None:
        if weights.ndim != 2 or weights.shape[1] != people or weights.shape[0] < 2:
            raise ValueError("weights must have shape (draws >= 2, people)")
        if not np.isfinite(weights).all() or np.any((weights < 0) | (weights % 1 != 0)):
            raise ValueError("weights must contain finite nonnegative integer counts")
        if not np.all(weights.sum(axis=1) == people):
            raise ValueError("each bootstrap row must retain the cohort size")


def stratified_counts(strata, *, draws=2000, seed=20261011):
    """Generate paired person counts from aligned, ordered stratum labels."""
    labels = np.asarray(strata)
    if labels.ndim != 1 or len(labels) < 2 or labels.dtype.kind not in "iuUS":
        raise ValueError("strata must be a one-dimensional vector of integer or text labels")
    if type(draws) is not int or draws < 2:
        raise ValueError("draws must be an integer of at least two")
    pools = [np.flatnonzero(labels == label) for label in np.unique(labels)]
    counts = np.empty((draws, len(labels)), dtype=np.int32)
    rng = np.random.default_rng(seed)
    for i in range(draws):
        sampled = np.concatenate([rng.choice(pool, len(pool), replace=True) for pool in pools])
        counts[i] = np.bincount(sampled, minlength=len(labels))
    return counts


def _weights(people, resamples):
    full = np.ones((1, people), dtype=float) / people
    if resamples is None:
        return full
    normalized = resamples.astype(float) / resamples.sum(axis=1, keepdims=True)
    return np.concatenate((full, normalized), axis=0)


def _scores(human, generated, item_indices):
    items = np.asarray(item_indices)
    selected_human = human[..., items]
    valid = np.isfinite(selected_human).all(axis=1)
    eligible = valid.any(axis=1)
    valid = valid[eligible]
    denominator = valid.sum(axis=1)
    human_items = selected_human[eligible]
    human_totals = np.where(valid[:, None, :], human_items, 0).sum(axis=-1, dtype=float)
    model_items = generated[:, :, :, eligible][..., items]
    model_totals = np.where(
        valid[None, None, None, :, None, :], model_items, 0
    ).sum(axis=-1, dtype=float)
    human_count = denominator[:, None]
    model_count = denominator[None, None, None, :, None]
    return GroupScores(
        human_totals / human_count,
        model_totals / model_count,
        eligible,
        np.diff(human_totals, axis=-1) / human_count,
        np.diff(model_totals, axis=-1) / model_count,
    )


def _directions(values, band):
    return (values > band).astype(np.int8) - (values < -band).astype(np.int8)


def _summarize(samples):
    point = float(samples[0])
    if len(samples) == 1:
        return point, None, None, 0
    finite = samples[1:][np.isfinite(samples[1:])]
    if not len(finite):
        return point, None, None, 0
    lower, upper = np.quantile(finite, (0.025, 0.975))
    return point, float(lower), float(upper), int(len(finite))


def _row(group, question, metric, period, samples, model=None, condition=None, people=None):
    if people == 0:
        estimate = lower = upper = None
        defined = 0
    else:
        estimate, lower, upper, defined = _summarize(np.asarray(samples, dtype=float))
    return {
        "group": group,
        "question": question,
        "model": model or "Human survey",
        "condition": condition or "Human survey",
        "metric": metric,
        "period": period,
        "estimate": estimate,
        "lower": lower,
        "upper": upper,
        "n_bootstrap_defined": defined,
        "n_people": people,
    }


def analyze(human, generated, weights, band):
    """Return primary-condition rows and paired Current-History contrast rows."""
    validate(human, generated, weights, band)
    people_total = human.shape[0]
    primary = []
    contrasts = []
    for group, item_indices in GROUPS.items():
        scores = _scores(human, generated, item_indices)
        cohort_weights = _weights(people_total, weights)[:, scores.eligible]
        weight_sum = cohort_weights.sum(axis=1, keepdims=True)
        cohort_weights = np.divide(
            cohort_weights,
            weight_sum,
            out=np.full_like(cohort_weights, np.nan),
            where=weight_sum > 0,
        )
        people = int(scores.eligible.sum())
        human_scores = scores.human
        model = scores.generated
        human_change = scores.human_change
        model_change = scores.generated_change

        human_mean = cohort_weights @ human_scores
        human_group_change = np.diff(human_mean, axis=-1)
        model_mean = np.einsum("bp,mcrpw->bmcrw", cohort_weights, model)
        model_group_change = np.diff(model_mean, axis=-1)
        group_gap = model_mean - human_mean[:, None, None, None, :]
        group_change_gap = model_group_change - human_group_change[:, None, None, None, :]

        individual_score_mae = np.einsum(
            "bp,mcrpw->bmcrw",
            cohort_weights,
            np.abs(model - human_scores[None, None, None, :, :]),
        ).mean(axis=3)
        individual_change_mae = np.einsum(
            "bp,mcrpw->bmcrw",
            cohort_weights,
            np.abs(model_change - human_change[None, None, None, :, :]),
        ).mean(axis=3)
        direction_agreement = np.einsum(
            "bp,mcrpw->bmcrw",
            cohort_weights,
            100.0
            * (
                _directions(model_change, band)
                == _directions(human_change, band)[None, None, None, :, :]
            ),
        ).mean(axis=3)
        baseline_change_mae = cohort_weights @ np.abs(human_change)
        baseline_direction = cohort_weights @ (
            100.0 * (_directions(human_change, band) == 0)
        )

        for wave, year in enumerate(YEARS):
            primary.append(_row(group, "SQ1", "human_group_mean", year, human_mean[:, wave], people=people))
        for period, label in enumerate(PERIODS):
            primary.append(
                _row(
                    group,
                    "SQ1",
                    "human_group_mean_change",
                    label,
                    human_group_change[:, period],
                    people=people,
                )
            )
            primary.append(
                _row(
                    group,
                    "SQ2",
                    "human_baseline_change_mae",
                    label,
                    baseline_change_mae[:, period],
                    condition="Human baseline",
                    people=people,
                )
            )
            primary.append(
                _row(
                    group,
                    "SQ2",
                    "human_baseline_direction_agreement_pct",
                    label,
                    baseline_direction[:, period],
                    condition="Human baseline",
                    people=people,
                )
            )

        condition_metrics = {
            "group_mean_signed_bias": group_gap.mean(axis=3),
            "group_mean_absolute_error": np.abs(group_gap).mean(axis=3),
            "group_mean_change_signed_error": group_change_gap.mean(axis=3),
            "group_mean_change_absolute_error": np.abs(group_change_gap).mean(axis=3),
            "individual_score_mae": individual_score_mae,
            "individual_change_mae": individual_change_mae,
            "direction_agreement_pct": direction_agreement,
        }
        for model_index, model_name in enumerate(MODELS):
            for condition_index, condition_name in enumerate(CONDITIONS):
                for wave, year in enumerate(YEARS):
                    primary.append(
                        _row(
                            group,
                            "SQ1",
                            "model_group_mean",
                            year,
                            model_mean[:, model_index, condition_index, :, wave].mean(axis=1),
                            model_name,
                            condition_name,
                            people,
                        )
                    )
                    for metric in (
                        "group_mean_signed_bias",
                        "group_mean_absolute_error",
                        "individual_score_mae",
                    ):
                        primary.append(
                            _row(
                                group,
                                "SQ1" if metric.startswith("group") else "SQ2",
                                metric,
                                year,
                                condition_metrics[metric][:, model_index, condition_index, wave],
                                model_name,
                                condition_name,
                                people,
                            )
                        )
                for interval, label in enumerate(PERIODS):
                    primary.append(
                        _row(
                            group,
                            "SQ1",
                            "model_group_mean_change",
                            label,
                            model_group_change[:, model_index, condition_index, :, interval].mean(axis=1),
                            model_name,
                            condition_name,
                            people,
                        )
                    )
                    for metric in (
                        "group_mean_change_signed_error",
                        "group_mean_change_absolute_error",
                        "individual_change_mae",
                        "direction_agreement_pct",
                    ):
                        values = condition_metrics[metric][:, model_index, condition_index, interval]
                        primary.append(
                            _row(
                                group,
                                "SQ1" if metric.startswith("group") else "SQ2",
                                metric,
                                label,
                                values,
                                model_name,
                                condition_name,
                                people,
                            )
                        )
                        if metric == "individual_change_mae":
                            difference = values - baseline_change_mae[:, interval]
                            primary.append(
                                _row(
                                    group,
                                    "SQ2",
                                    "model_minus_human_baseline_change_mae",
                                    label,
                                    difference,
                                    model_name,
                                    condition_name,
                                    people,
                                )
                            )
                        elif metric == "direction_agreement_pct":
                            difference = values - baseline_direction[:, interval]
                            primary.append(
                                _row(
                                    group,
                                    "SQ2",
                                    "model_minus_human_baseline_direction_pp",
                                    label,
                                    difference,
                                    model_name,
                                    condition_name,
                                    people,
                                )
                            )

            effects = {
                "group_mean_error_reduction": condition_metrics["group_mean_absolute_error"][:, model_index, 0]
                - condition_metrics["group_mean_absolute_error"][:, model_index, 1],
                "individual_score_error_reduction": condition_metrics["individual_score_mae"][:, model_index, 0]
                - condition_metrics["individual_score_mae"][:, model_index, 1],
                "group_mean_change_error_reduction": condition_metrics["group_mean_change_absolute_error"][:, model_index, 0]
                - condition_metrics["group_mean_change_absolute_error"][:, model_index, 1],
                "individual_change_error_reduction": condition_metrics["individual_change_mae"][:, model_index, 0]
                - condition_metrics["individual_change_mae"][:, model_index, 1],
                "direction_agreement_gain_pp": condition_metrics["direction_agreement_pct"][:, model_index, 1]
                - condition_metrics["direction_agreement_pct"][:, model_index, 0],
            }
            for metric, values in effects.items():
                periods = YEARS if values.shape[-1] == 3 else PERIODS
                for index, label in enumerate(periods):
                    contrasts.append(
                        _row(
                            group,
                            "SQ3",
                            metric,
                            label,
                            values[:, index],
                            model_name,
                            "History versus Current",
                            people,
                        )
                    )
    return primary, contrasts
