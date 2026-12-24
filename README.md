# Evaluating How Well Large Language Models Reproduce Within-Person Symptom Changes in a Longitudinal Survey

This repository contains the statistical analysis and figure code for the three study questions below. It compares questionnaire ratings from the Taiwan Youth Project with the corresponding simulated ratings from Qwen 3.8 and Ministral 3. The code reads saved ratings. It makes no model calls and needs no network connection after installation.

## Code license and data access

The [MIT License](LICENSE) applies only to the original Python source code written by the study authors, including the analysis, plotting and test scripts. Third-party software and other materials retain their own terms.

The code license excludes survey data, questionnaires, codebooks, participant records, prompt templates, model responses, aggregate results, figures, and manuscript text. It grants no rights to redistribute these materials.

Obtain the Taiwan Youth Project public-use files directly from the Survey Research Data Archive (SRDA) at Academia Sinica. Follow the [SRDA Membership Agreement](https://srda.sinica.edu.tw/user/agreement) and the terms of each release. Section 6.5 requires authorization to share SRDA data with others. The survey data are available separately for [2005](https://doi.org/10.6141/TW-SRDA-C00238_3-2), [2007](https://doi.org/10.6141/TW-SRDA-C00272_2-2), and [2009](https://doi.org/10.6141/TW-SRDA-D00124_1-2).

## What the analysis measures

For each person, score the same eligible symptom items in 2005, 2007 and 2009. Subtract that person's own three-wave mean from each wave's score. Calculate this mean separately for the human survey and for each model, condition and run. A positive value indicates more severe symptoms than that person's average. Category agreement means both deviations were above, at or below their respective means in the same wave.

**Current** uses the participant's background and experiences reported at that wave. **History** also includes experiences from earlier study waves. Neither condition receives the person's symptom ratings. Both conditions share the same 2005 answers within a model and run, so the History comparison uses the two later waves.

| Question | Main comparison | Code | Figures and tables |
| --- | --- | --- | --- |
| **SQ1.** Accuracy with information from the same wave alone | Distributions, mean absolute error (MAE) and category agreement across three waves | `reproduce.py`, `summarize.py` | Figures 3–4 and S1–S2. Tables S4, S4a, S8, S8a, S9 and S12 |
| **SQ2.** Effect of adding earlier reports of life events | History against Current in 2007 and 2009 | `later_waves.py`, `reproduce.py` | Figures 5–6. Tables 2, S5, S6, S6a, S6b, S10, S11a and S11b |
| **SQ3.** Differences between female and male participants | Female minus male mean deviation at each wave | `reproduce.py`, `sq3_details.py`, `run_details.py` | Figures 7–8 and S3–S9. Tables 3, S7 and S13 |
| Reliability of the survey scores, and accuracy for the same person against other people of the same recorded sex | Current, 16-item index | `extra_checks.py` | Tables S1d and S9a |

A positive MAE reduction means Current minus History. A positive change in agreement means History minus Current, in percentage points. The study includes 1,253 participants and three runs per model. The 2,000 stratified bootstrap resamples draw participants with all their waves and runs together. The three runs stay fixed. The [analysis guide](Code/README.md) documents item membership, eligibility, resampling and the input format.

## Run from the project root

Use a clean virtual environment. The authors used Python 3.14, NumPy 2.4.2 and Matplotlib 3.10.7.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s Code
python Code/run_study.py --demo --out demo
```

The demo uses 72 fictional participants. It runs every calculation, including the paired confidence intervals. Its numbers have no empirical meaning.

Researchers with an aligned panel in the [specified format](Code/README.md) can run the same calculations on their own ratings.

```sh
python Code/run_study.py --input /secure/panel.npz --out results
```

`results/Tables/` receives the statistical tables. `results/Paper/` receives the values for Tables 2, 3, S9, S10, S11a, S11b and S12, the changes between consecutive waves, the 16 individual items and the additional checks.

The [figure programs](Plotting/README.md) redraw Figures 3–8 and S1–S9 from aggregate estimates. Figures 1 and 2 illustrate the design and contain no calculations.

## What is not here

This repository contains code only. It holds no survey records, participant profiles, prompts, model replies or empirical results. The figure programs need the aggregate tables from the supplementary files of the article. The analysis starts after record linkage and response generation, so it cannot reproduce model generation, runtime or token counts.

`legacy/` keeps earlier group-mean and adjacent-wave analyses for historical reference. They used Qwen 3.8 and Gemma 4 and are not part of the article. Run those commands from inside that directory only.
