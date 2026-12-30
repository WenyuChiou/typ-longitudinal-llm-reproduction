# Evaluating How Well Large Language Models Reproduce Within-Person Symptom Fluctuations in a Longitudinal Survey

This repository contains the statistical analysis and figure code for the three study questions below. It compares questionnaire ratings from the Taiwan Youth Project with the corresponding simulated ratings from Qwen 3.8 and Ministral 3. The code reads saved ratings. It makes no model calls and needs no network connection after installation.

## Code license and data access

The [MIT License](LICENSE) applies only to the original Python source code written by the study authors, including the analysis, plotting and test scripts. Third-party software and other materials retain their own terms.

The code license excludes survey data, questionnaires, codebooks, participant records, prompt templates, model responses, aggregate results, figures, and manuscript text. It grants no rights to redistribute these materials.

Obtain the Taiwan Youth Project public-use files directly from the Survey Research Data Archive (SRDA) at Academia Sinica. Follow the [SRDA Membership Agreement](https://srda.sinica.edu.tw/user/agreement) and the terms of each release. Section 6.5 requires authorization to share SRDA data with others. The survey data are available separately for [2005](https://doi.org/10.6141/TW-SRDA-C00238_3-2), [2007](https://doi.org/10.6141/TW-SRDA-C00272_2-2), and [2009](https://doi.org/10.6141/TW-SRDA-D00124_1-2).

## Results in manuscript version 73

The table numbers below refer to the article and its supplement. The original filenames in the scripts have been retained for compatibility. Table 1 describes the symptom groups. Table 2 summarizes how to assess the simulations. Neither is a numerical output of the scripts.

For each person, score the same eligible symptom items in 2005, 2007 and 2009. Subtract that person's own three-wave mean from each wave's score. Calculate this mean separately for the human survey and for each model, condition and run. A positive value indicates more severe symptoms than that person's average. Category agreement means both deviations were above, at or below their respective means in the same wave.

**Current** uses the participant's background and experiences reported at that wave. **History** also includes experiences from earlier study waves. Neither condition receives the person's symptom ratings. Both conditions share the same 2005 answers within a model and run, so the History comparison uses the two later waves.

| Question | Main comparison | Code | Figures and tables |
| --- | --- | --- | --- |
| **SQ1.** How well do the models reproduce symptom fluctuations with same-wave information? | Spread, mean absolute error (MAE) and category agreement across three waves | `reproduce.py`, `summarize.py`, `within_person_sd.py` | Figures 3–4 and S1–S2. Tables S4b–S4e and S8a |
| **SQ2.** Does adding earlier life events improve the estimates? | History versus Current in 2007 and 2009 | `summarize.py`, `later_waves.py`, `reproduce.py` | Figures 5–6. Tables S5a and S6a–S6c |
| **SQ3.** Do the models reproduce differences by sex? | Female minus male mean deviations by wave, changes over time and item results | `reproduce.py`, `sq3_details.py` | Figures 7–8 and S3–S9. Tables S7 and S7a |
| Survey reliability and comparisons with other participants | Reliability across waves and matching within sex | `extra_checks.py` | Tables S1d and S9 |
| Results by run | Both conditions, including wave-specific estimates | `run_details.py`, `summarize.py`, `paper_tables.py` | Tables S10, S11a and S11b |

A positive MAE reduction means Current minus History. A positive change in agreement means History minus Current, in percentage points. The study includes 1,253 participants and three runs per model. The 2,000 stratified bootstrap resamples draw participants with all their waves and runs together. The three runs stay fixed. The [analysis guide](Code/README.md) documents item membership, eligibility, resampling and the input format.

## Run from the project root

Use a clean virtual environment. The authors used Python 3.14, NumPy 2.4.2 and Matplotlib 3.10.7.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s Code
python Code/run_study.py --demo --out demo
```

The demo uses 72 fictional participants. It exercises the included analysis routines, including paired confidence intervals. Its numbers have no empirical meaning.

Researchers with an aligned panel in the [specified format](Code/README.md) can run the same calculations on their own ratings.

```sh
python Code/run_study.py --input /secure/panel.npz --out results
```

`results/Tables/` contains the calculated summaries. `results/Paper/` contains selected comparisons. For example, `Table_2.csv` supplies index estimates for Tables S6a and S6c, `Table_3.csv` corresponds to S7a, `Table_S9.csv` to S4d and `Table_S12.csv` to S4e.

The [figure programs](Plotting/README.md) cover Figures 3–8 and S1–S9. These scripts require specific input files. The original plotting files and some layouts predate version 73. Figures 1 and 2 illustrate the study design.

For Table S5a, subtract `q25` from `q75` in `Distributions.csv`. Table S8 reports unchanged scores across all three waves. That statistic has no direct output in this repository.

## Scope of the release

Use these guides for manuscript numbering and data availability. Some older script comments refer to Table 2, S8a or S12 and describe inputs as supplied or public. Those labels refer to earlier working files. No such inputs are provided.

Only code and documentation are distributed. The authors do not supply survey records, linked profiles, participant-specific prompts, simulated responses, or numerical data files for analysis or plotting. The supplement reports summary findings within the document. Access to the surveys alone is insufficient to reproduce the study estimates. Recalculation requires corresponding model responses. Neither the demo nor the public repository regenerates the original simulations or the exact published figures.

## Citation

When using the code, cite the [repository](https://github.com/WenyuChiou/typ-longitudinal-llm-reproduction) and identify the commit used. Cite the three SRDA releases separately when using their data.
