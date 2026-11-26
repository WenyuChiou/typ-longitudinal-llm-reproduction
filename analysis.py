"""Paired bootstrap for longitudinal score and change sensitivity."""

from math import prod

import numpy as np


GROUPS = {
    "16-item index": tuple(range(1, 17)),
    "Somatization": (1, 2, 6, 8, 9, 10),
    "Sleep difficulties": (7, 12, 13),
    "Depressive symptoms": (3, 4, 5, 16),
    "Hostility": (11, 14, 15),
}
MODELS = ("Qwen 3.8 27B", "Gemma 4 12B")
CONDITIONS = ("Current", "History")
SCORE_PERIODS = ("2005", "2007", "2009", "pooled")
CHANGE_PERIODS = ("2005-2007", "2007-2009", "pooled")
SCORE_ERRORS = ("group_absolute_error", "individual_score_mae")
CHANGE_ERRORS = ("group_change_error", "individual_change_mae")
AGREEMENTS = ("fixed_band_agreement", "exact_sign_agreement")


def _repeat_subsets(repeats):
    full = tuple(range(repeats))
    subsets = {"ALL": full}
    for repeat in full:
        subsets[f"R{repeat + 1}"] = (repeat,)
    if repeats > 2:
        for omitted in full:
            selected = tuple(repeat for repeat in full if repeat != omitted)
            label = "+".join(f"R{repeat + 1}" for repeat in selected)
            subsets[label] = selected
    return subsets


def _group_scores(human, generated, common_items, items):
    mask = common_items[:, items]
    eligible = mask.any(axis=-1)
    mask = mask[eligible]
    count = mask.sum(axis=-1)
    human_items = human[eligible][..., items]
    model_items = np.moveaxis(generated[:, :, :, eligible], 3, 0)[..., items]
    human_totals = np.where(mask[:, None, :], human_items, 0).sum(axis=-1, dtype=float)
    model_mask = mask[:, None, None, None, None, :]
    model_totals = np.where(model_mask, model_items, 0).sum(axis=-1, dtype=float)
    human_count = count[:, None]
    model_count = count[:, None, None, None, None]
    return (
        eligible,
        human_totals / human_count,
        model_totals / model_count,
        np.diff(human_totals, axis=-1) / human_count,
        np.diff(model_totals, axis=-1) / model_count,
    )


def _bootstrap_means(weights, samples):
    """Apply the same person-weight vectors to all statistics in one group."""
    weight_sum = weights.sum(axis=1, keepdims=True)
    normalized = np.divide(weights, weight_sum, out=np.zeros_like(weights), where=weight_sum > 0)
    widths = [prod(values.shape[1:]) for values in samples.values()]
    columns = np.concatenate(
        [values.reshape(weights.shape[1], width) for values, width in zip(samples.values(), widths)],
        axis=1,
    )
    means = normalized @ columns
    means[weight_sum[:, 0] == 0] = np.nan
    blocks = np.split(means, np.cumsum(widths[:-1]), axis=1)
    return {
        key: block.reshape(weights.shape[0], *values.shape[1:])
        for (key, values), block in zip(samples.items(), blocks)
    }


def _with_pooled(values):
    return np.concatenate((values, values.mean(axis=-1, keepdims=True)), axis=-1)


def _pearson(human_mean, model_mean, human_second, model_second, cross):
    """Calculate Pearson r for each repeat and adjacent interval."""
    human_mean = human_mean[:, None, None, None, :]
    human_second = human_second[:, None, None, None, :]
    human_var = human_second - human_mean**2
    model_var = model_second - model_mean**2
    tolerance = 32 * np.finfo(float).eps
    valid = (human_var > tolerance * human_second) & (model_var > tolerance * model_second)
    scale = np.sqrt(np.maximum(human_var, 0)) * np.sqrt(np.maximum(model_var, 0))
    r = np.divide(cross - human_mean * model_mean, scale, out=np.full_like(cross, np.nan), where=valid)
    return np.clip(r, -1, 1)


def _group_statistics(weights, human_scores, model_scores, human_change, model_change, band, subsets):
    matched_human_scores = human_scores[:, None, None, None, :]
    matched_human_change = human_change[:, None, None, None, :]
    human_sign = np.sign(human_change)
    model_sign = np.sign(model_change)
    human_flat = np.abs(human_change) <= band
    model_flat = np.abs(model_change) <= band
    human_direction = np.where(human_flat, 0, human_sign)
    model_direction = np.where(model_flat, 0, model_sign)
    samples = {
        "human_group_mean": human_scores,
        "model_group_mean": model_scores,
        "signed_bias": model_scores - matched_human_scores,
        "individual_score_mae": np.abs(model_scores - matched_human_scores),
        "human_group_signed_change": human_change,
        "model_group_signed_change": model_change,
        "signed_change_error": model_change - matched_human_change,
        "individual_change_mae": np.abs(model_change - matched_human_change),
        "fixed_band_agreement": 100 * (model_direction == human_direction[:, None, None, None, :]),
        "exact_sign_agreement": 100 * (model_sign == human_sign[:, None, None, None, :]),
        "human_mean_absolute_change": np.abs(human_change),
        "model_mean_absolute_change": np.abs(model_change),
        "zero_change_prevalence": 100 * (model_change == 0),
        "human_zero_change_prevalence": 100 * (human_change == 0),
        "reference_fixed_band_agreement": 100 * human_flat,
        "human_change_squared": human_change**2,
        "model_change_squared": model_change**2,
        "cross_change": model_change * matched_human_change,
    }
    for subset, selected in subsets.items():
        if len(selected) > 1:
            selected_scores = np.take(model_scores, selected, axis=3)
            selected_changes = np.take(model_change, selected, axis=3)
            samples["repeat_score_sd", subset] = selected_scores.std(axis=3, ddof=1)
            samples["repeat_change_sd", subset] = selected_changes.std(axis=3, ddof=1)

    means = _bootstrap_means(weights, samples)
    correlation = _pearson(
        means["human_group_signed_change"], means["model_group_signed_change"],
        means["human_change_squared"], means["model_change_squared"], means["cross_change"],
    )
    human_annual = {"group_mean": _with_pooled(means["human_group_mean"])}
    human_longitudinal = {
        "group_signed_change": _with_pooled(means["human_group_signed_change"]),
        "mean_absolute_change": _with_pooled(means["human_mean_absolute_change"]),
        "zero_change_prevalence": _with_pooled(means["human_zero_change_prevalence"]),
    }
    reference = {
        "individual_change_mae": human_longitudinal["mean_absolute_change"],
        "fixed_band_agreement": _with_pooled(means["reference_fixed_band_agreement"]),
        "exact_sign_agreement": human_longitudinal["zero_change_prevalence"],
    }
    model_annual = {
        "group_mean": _with_pooled(means["model_group_mean"]),
        "signed_bias": _with_pooled(means["signed_bias"]),
        "group_absolute_error": _with_pooled(np.abs(means["signed_bias"])),
        "individual_score_mae": _with_pooled(means["individual_score_mae"]),
    }
    model_longitudinal = {
        "group_signed_change": _with_pooled(means["model_group_signed_change"]),
        "group_change_bias": _with_pooled(means["signed_change_error"]),
        "group_change_error": _with_pooled(np.abs(means["signed_change_error"])),
        "individual_change_mae": _with_pooled(means["individual_change_mae"]),
        "fixed_band_agreement": _with_pooled(means["fixed_band_agreement"]),
        "exact_sign_agreement": _with_pooled(means["exact_sign_agreement"]),
        "mean_absolute_change": _with_pooled(means["model_mean_absolute_change"]),
        "zero_change_prevalence": _with_pooled(means["zero_change_prevalence"]),
        "change_correlation": _with_pooled(correlation),
    }
    human_amplitude = human_longitudinal["mean_absolute_change"][:, None, None, None, :]
    model_amplitude = model_longitudinal["mean_absolute_change"]
    model_longitudinal["shrinkage_ratio"] = np.divide(
        model_amplitude, human_amplitude, out=np.full_like(model_amplitude, np.nan),
        where=human_amplitude > 0,
    )
    repeat_sd = {key: _with_pooled(values) for key, values in means.items() if isinstance(key, tuple)}
    return human_annual, human_longitudinal, reference, model_annual, model_longitudinal, repeat_sd


def _add_rows(rows, values, periods, group, subset, model, condition, metric, n_people):
    for column, period in enumerate(periods):
        bootstrap = values[1:, column]
        defined = bootstrap[np.isfinite(bootstrap)]
        lower, upper = np.percentile(defined, [2.5, 97.5]) if defined.size else (np.nan, np.nan)
        rows.append({
            "group": group,
            "subset": subset,
            "model": model,
            "condition": condition,
            "metric": metric,
            "period": period,
            "estimate": float(values[0, column]) if np.isfinite(values[0, column]) else None,
            "lower": float(lower) if np.isfinite(lower) else None,
            "upper": float(upper) if np.isfinite(upper) else None,
            "n_bootstrap_defined": int(defined.size),
            "n_people": n_people,
        })


def analyze(human, generated, weights, band):
    """Return point estimates and paired 95% bootstrap percentile intervals.

    People contribute where a group has at least one item observed in all
    three waves. Model and human scores use that same person-specific set. Each
    bootstrap row contains sampled-person multiplicities on the original roster.
    Model errors are calculated within repeats before averaging. Pooled entries
    give each wave or interval equal weight, and pooled shrinkage divides pooled
    model amplitude by pooled human amplitude. A positive contrast favors the
    model over the zero-change reference or History over Current. Agreement and
    prevalence are percentages. Undefined statistics are returned as None.
    """
    subsets = _repeat_subsets(generated.shape[2])
    common_items = np.isfinite(human).all(axis=1)
    rows = []
    for group, items in GROUPS.items():
        eligible, human_scores, model_scores, human_change, model_change = _group_scores(
            human, generated, common_items, np.array(items) - 1,
        )
        n_people = int(eligible.sum())
        group_weights = np.vstack((np.ones(n_people), weights[:, eligible]))
        human_annual, human_longitudinal, reference, model_annual, model_longitudinal, repeat_sd = (
            _group_statistics(group_weights, human_scores, model_scores, human_change, model_change, band, subsets)
        )
        for subset, selected in subsets.items():
            for period_metrics, periods, condition in (
                (human_annual, SCORE_PERIODS, "Observed"),
                (human_longitudinal, CHANGE_PERIODS, "Observed"),
                (reference, CHANGE_PERIODS, "Reference"),
            ):
                for metric, values in period_metrics.items():
                    _add_rows(rows, values, periods, group, subset, "Human", condition, metric, n_people)

            annual = {
                metric: np.take(values, selected, axis=3).mean(axis=3)
                for metric, values in model_annual.items()
            }
            longitudinal = {
                metric: np.take(values, selected, axis=3).mean(axis=3)
                for metric, values in model_longitudinal.items()
            }
            if len(selected) > 1:
                annual["repeat_score_sd"] = repeat_sd["repeat_score_sd", subset]
                longitudinal["repeat_change_sd"] = repeat_sd["repeat_change_sd", subset]

            for model_index, model in enumerate(MODELS):
                for condition_index, condition in enumerate(CONDITIONS):
                    for period_metrics, periods in ((annual, SCORE_PERIODS), (longitudinal, CHANGE_PERIODS)):
                        for metric, values in period_metrics.items():
                            series = values[:, model_index, condition_index, :]
                            _add_rows(rows, series, periods, group, subset, model, condition, metric, n_people)
                    for metric in reference:
                        series = longitudinal[metric][:, model_index, condition_index, :]
                        sign = 1 if metric in AGREEMENTS else -1
                        advantage = sign * (series - reference[metric])
                        _add_rows(rows, advantage, CHANGE_PERIODS, group, subset, model, condition,
                                  f"{metric}_advantage", n_people)

                for metric_names, period_metrics, periods in (
                    (SCORE_ERRORS, annual, SCORE_PERIODS),
                    (CHANGE_ERRORS + AGREEMENTS, longitudinal, CHANGE_PERIODS),
                ):
                    for metric in metric_names:
                        current = period_metrics[metric][:, model_index, 0, :]
                        history = period_metrics[metric][:, model_index, 1, :]
                        sign = 1 if metric in AGREEMENTS else -1
                        _add_rows(rows, sign * (history - current), periods, group, subset, model,
                                  "History contrast", f"{metric}_gain", n_people)
    return rows
