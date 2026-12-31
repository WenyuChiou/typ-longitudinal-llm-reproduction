# Guide to the paper and supplement

[Repository home](../README.md) · [Analysis guide](../Code/README.md) · [Plotting guide](../Plotting/README.md)

The numbering follows [PsyArXiv version 2](https://doi.org/10.31234/tw682_v2). The supplement follows the main text in the same PDF. Version 1 predates Table S7b. The scripts preserve earlier filenames, so use the tables below to match outputs to the paper.

Figures 1 and 2 illustrate the study design. Table 1 defines the symptom groups, and Table 2 describes the evaluation criteria. The statistical scripts do not generate these four items.

## SQ1

**Individual fluctuations with current information.** For each wave, subtract the participant's own three-wave mean from their score. Do this separately for the survey and each model, condition and run. Agreement means that the survey and model place the same person in the same category that year (above, at or below their respective means).

| Paper | What to look for | Where to start |
| --- | --- | --- |
| Figures 3–4, S1–S2 | Distributions, paired deviations, error and agreement | [Figure scripts](../Plotting/README.md) |
| Tables S4b, S8a | Spread and mean of deviations at each wave | [Summaries](../Code/summarize.py) · `Tables/Distributions.csv` |
| Table S4c | Variation across years within the same person | [Within-person SD](../Code/within_person_sd.py) |
| Tables S4d, S4e | Mean absolute error (MAE), agreement and identification of above-average scores | [Paper tables](../Code/paper_tables.py) · `Paper/Table_S9.csv` and `Paper/Table_S12.csv` |

## SQ2

**Adding earlier life events.** *Current* uses background information and life events reported at the survey wave. *History* adds life events reported at earlier waves. Both exclude participants’ symptom ratings. The conditions share the same 2005 responses within each model and run. The comparison therefore covers 2007 and 2009.

| Paper | What to look for | Where to start |
| --- | --- | --- |
| Figures 5–6 | Distributions, error and agreement under both conditions | [Main figures](../Plotting/code/draw_main.py) |
| Table S5a | Interquartile range | Subtract `q25` from `q75` in `Tables/Distributions.csv` |
| Tables S6a–S6c | Pooled results, estimates by run and paired differences | [Later waves](../Code/later_waves.py) · `Paper/Table_2.csv` provides index estimates for S6a and S6c |

A positive reduction in MAE means less error with *History* (*Current* minus *History*). A positive change in agreement means more agreement with *History* (*History* minus *Current*, in percentage points).

## SQ3

**Differences by sex.** At each wave, subtract the male mean from the female mean. The original scores and the deviations from each person's average answer different questions.

| Paper | What to look for | Where to start |
| --- | --- | --- |
| Figures 7–8, S3–S9 | Survey and model comparisons by sex, wave and item | [Figure scripts](../Plotting/README.md) |
| Tables S7, S7a | Differences in mean deviations and errors in those differences | [Analysis](../Code/reproduce.py) · `Paper/Table_3.csv` supplies S7a |
| Table S7b | Differences in original scores and changes in depressive symptoms | [Calculation steps](../Code/README.md#table-s7b-and-table-s8) · `Tables/Table_S7_Sex_Contrasts.csv` and `Paper/SQ3_Changes.csv` |

## Other checks

| Supplement | Calculation |
| --- | --- |
| S1d, S9 | [Survey reliability and comparisons with other participants](../Code/README.md#two-additional-checks) |
| S8, S14 | [Unchanged scores](../Code/README.md#table-s7b-and-table-s8) and minimum scores (`Tables/Minimum_scores.csv`) |
| S10, S11a, S11b | [Results by run](../Code/README.md#wave-and-group-results-within-each-run) and [pooled estimates](../Code/summarize.py) |
| S2a, S15 | Runtime and prompt counts require private execution records. They cannot be reconstructed from ratings alone. |

The study used three runs per model. For the 2,000 stratified bootstrap samples, each participant's waves and runs stay together. The three runs are fixed. See [scoring and uncertainty](../Code/README.md#scoring-and-uncertainty) for eligibility and estimation details.

## Working with your own panel

Prepare a [paired panel](../Code/README.md#use-a-separate-panel) and run this command from the repository root with a new output directory.

```sh
python Code/run_study.py --input /secure/panel.npz --out results
```

The analysis starts with aligned survey and model ratings. Sample selection, record linkage, prompt development and model selection require separate records. The [plotting guide](../Plotting/README.md) lists the specific inputs needed to reproduce each figure. The fictional demo checks the calculations and does not generate the original figures.

## Access and version history

Obtain survey files from the Survey Research Data Archive (SRDA) at Academia Sinica under the [membership agreement](https://srda.sinica.edu.tw/user/agreement) and the terms of each release. Cite the three survey releases when using those data. The authors do not redistribute study data. The [code license](../LICENSE) excludes data, questionnaires, codebooks, prompts, model responses, results, figures and manuscript text. Third-party software retains its own terms.

The analysis follows [commit 30ca8786](https://github.com/WenyuChiou/typ-longitudinal-llm-reproduction/tree/30ca87868730e0ec22605a2e13557fda661c223b). That commit preserves an earlier plotting implementation. The current scripts use the layouts in the manuscript. Cite the preprint and identify the repository commit when reusing the code.
