# Evaluating How Well Large Language Models Reproduce Within-Person Symptom Fluctuations in a Longitudinal Survey

This repository contains the statistical analysis and figure code for the three study questions below. It uses saved questionnaire ratings from the Taiwan Youth Project and the corresponding simulated ratings from Qwen 3.8 and Gemma 4. All commands run locally after installation. They make no model calls.

## Code license and data access

The [MIT License](LICENSE) applies only to the original Python source code written by the study authors, including the analysis, plotting and test scripts. Third-party software and other materials retain their own terms.

The code license excludes survey data, questionnaires, codebooks, participant records, prompt templates, model responses, aggregate results, figures, and manuscript text. It grants no rights to redistribute these materials.

Obtain the Taiwan Youth Project public-use files directly from the Survey Research Data Archive (SRDA) at Academia Sinica. Follow the [SRDA Membership Agreement](https://srda.sinica.edu.tw/user/agreement) and the terms of each release. Section 6.5 requires authorization to share SRDA data with others. The survey data are available separately for [2005](https://doi.org/10.6141/TW-SRDA-C00238_3-2), [2007](https://doi.org/10.6141/TW-SRDA-C00272_2-2), and [2009](https://doi.org/10.6141/TW-SRDA-D00124_1-2).

## What the analysis measures

For each person, score the same eligible symptom items in 2005, 2007 and 2009. Subtract that person's own three-wave mean from each wave's score. Calculate this mean separately for the human survey and for each model, condition and run. A positive value indicates more severe symptoms than that person's average. Category agreement means both deviations were above, at or below their respective means in the same wave. It does not measure change between adjacent waves.

**Current** uses the participant's background and experiences reported at that wave. **History** also includes experiences from earlier study waves. Neither condition receives the person's symptom ratings. Both conditions share the same 2005 answers within a model and run. Their 2005 deviations can differ because the later answers contribute to each three-wave mean.

1. **SQ1. Under Current, how accurately do LLMs identify when participants report more or less severe symptoms than usual and by how much?** Compare the distributions, category agreement and mean absolute error (MAE). See Figure 3, Figures S1–S2 and Tables S4, S4a, S8, S8a, S9 and S12.
2. **SQ2. For the same participants and waves, do simulated deviations agree more closely with those in the human survey under History than under Current?** A positive MAE reduction means Current minus History. For agreement, a positive change means History minus Current in percentage points. See Figure 4, Table 2, Tables S5–S6 and the per-run results in S10, S11a and S11b.
3. **SQ3. Under each condition, how closely do LLMs reproduce the observed difference between female and male participants in average symptom deviations at each wave?** Each contrast is the female mean minus the male mean. Table 3 subtracts the human contrast from the corresponding LLM contrast. See Figure 5 for the index and Figure 6 for the four symptom groups. Table S7 gives the estimates. Figure S3 shows the errors in those contrasts. Figure S4 shows original scores, Figure S5 covers changes between consecutive waves and Figures S6–S9 show deviations for each of the 16 items. Table S13 reports results within each group.

The study includes 1,253 participants and three runs per model. Each estimate uses the paired observations across runs. The 2,000 stratified bootstrap resamples draw participants with all their waves and runs together. The three runs stay fixed. The [analysis guide](Code/README.md) documents item membership, eligibility, the matching reference, Nash–Sutcliffe efficiency (NSE), resampling and the input schema.

## Run from the project root

Use a clean virtual environment. The reference environment uses Python 3.14, NumPy 2.4.2, Matplotlib 3.10.7, PyMuPDF 1.26.7 and Arial. Font substitutions can affect image layout. Use a fresh output path for each command and keep Python assertions enabled.

```sh
python -m pip install -r Code/requirements.txt
python -m unittest discover -s Code
python Code/run_study.py --demo --out demo
```

**Code only.** The demo uses 72 fictional participants. It checks the complete scoring and estimation path, including paired confidence intervals. Demo outputs have no empirical interpretation.

**Published summaries.** Extract the companion archive. From that folder run the following command. With a separate checkout, replace the period after `--bundle` with the path to the extracted folder that contains both `Tables/` and `Code/`.

```sh
python Code/run_study.py --bundle . --out replay
```

The command verifies 28 input files against the SHA-256 values in the code. It rebuilds Table S12 from the counts in S4a, checks both the paired contrasts and the three run-specific results, and exports the values for Tables 2, 3, S9, S10, S11a and S11b to `replay/Paper/`. It uses the archived participant bootstrap estimates and intervals. It cannot estimate new intervals from summary tables alone. Add `--tables-only` to skip plotting.

- `replay/Figures/` contains Figures 3–6 and S1–S9 as PDF, SVG and PNG.
- `replay/Word/` contains the manuscript images. Figures 3–6 use the PDF pages at 400 dpi. Figures S1–S9 use the native PNG files.
- Figures 1–2 illustrate the study design and prompts. Table 1 describes symptom groups. These are editorial materials. They are outside the numerical workflow.

**Authorized paired ratings.** Researchers with an aligned panel in the [specified format](Code/README.md) can run the calculations from item ratings. This command creates the 14 statistical CSV files in `results/Tables/` and the paper tables, distributions, histogram counts and plot inputs in `results/Paper/`.

```sh
python Code/run_study.py --input /secure/panel.npz --out results
```

For a check against the original study only, add `--check-against /path/to/extracted/companion`. This compares all 3,450 rows across the 14 result tables and eight additional figure CSV files (including the 50 rows for changes and 240 rows for individual items). It also checks both sets of violin profiles and the joint histograms. For both additional analyses, each draw pairs the LLM and survey estimates before the confidence intervals are calculated. The absolute tolerance is 1e-10. Matching the resampling intervals requires the original within-stratum order and run order. Use the study bundle for the manuscript-specific plot ranges.

## Access and version scope

The public code checkout contains no empirical data. The companion package provides aggregate results and redacted examples. The SRDA files contain the human survey responses only. Keep all participant records, joined panels, individual prompts and response logs outside this repository. The analysis starts after linkage and response generation. It cannot reproduce model generation, runtime or token counts.

The Git checkout keeps the earlier group-mean and adjacent-wave analyses under `legacy/` for historical reference. Run those commands from inside that directory only. The companion archive includes only the current analysis.
