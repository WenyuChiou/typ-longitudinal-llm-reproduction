# Analysis code

The table references below follow [PsyArXiv version 2](https://doi.org/10.31234/tw682_v2). Filenames are stable program identifiers and can differ from the corresponding table numbers. No study data files are supplied.

## Run the examples

The scripts score responses for each participant and wave, calculate deviations from each person's three-wave mean, and compare the human survey with the simulations. They use previously generated ratings and never contact a language model. The examples generate fictional records in memory. No research records, credentials or network connection are needed to run them once the dependencies are installed.

Use Python with NumPy. The authors used Python 3.14 and NumPy 2.4.2. Run these commands from the Code directory, choosing new output paths for each test.

    python reproduce.py --demo --out demo_tables
    python within_person_sd.py --demo --out demo_sd.csv
    python run_details.py --demo --out demo_run_tables
    python extra_checks.py --demo

The first command writes seven tables for 72 fictional participants. The second calculates the average within-person standard deviation. The third reports estimates for each run. The fourth runs the two additional checks described below. To run everything at once, use `python run_study.py --demo --out demo`. The first three examples share the first wave across conditions and include a missing survey rating. These outputs test the calculations only. They do not reproduce the empirical estimates.

## Use a separate panel

Registered members can download the three public-use surveys from the Survey Research Data Archive (SRDA). The study team does not redistribute the survey responses or share the individual profiles, prompts, or linked LLM ratings. The SRDA releases do not include those ratings. Researchers can apply the analysis to their own paired responses. The program starts after sample selection, record linkage, and response generation.

```sh
python reproduce.py --input panel.npz --out recalculated
```

Prepare one NumPy archive with `numpy.savez` and the following seven named arrays. Use numeric arrays and fixed-width Unicode strings. The loader disables pickle. Use the same participant order in every array. For repeatable resampling, maintain the same order of participants within each stratum and the same order of runs. No participant identifiers are needed.

| Array key | Shape | Contents |
| --- | --- | --- |
| `human` | (N, 3, 16) | Participant, wave, item. Encode missing or invalid human ratings as NaN. |
| `qwen_current`, `qwen_history` | (N, 3, 3, 16) each | Participant, run, wave, item. Provide complete model ratings. |
| `ministral_current`, `ministral_history` | (N, 3, 3, 16) each | Same axes as the Qwen arrays. |
| `sex` | (N,) | Recorded sex as the Unicode string `Female` or `Male`. Both groups are required. |
| `strata` | (N,) | Integer experience strata in the order given below. |

Use 2005, 2007 and 2009 in order, runs 1 through 3 and items S01 through S16 in questionnaire order (Table S1a). Convert valid ratings from 1–5 to 0–4 by subtracting one before saving. Current and History must have identical 2005 item responses for each model and run. The centered 2005 scores can still differ because each condition has its own three-wave mean.

The study panel comprised 1,253 participants, including 627 female and 626 male participants. The ordered stratum codes are 0 for all six experience types absent throughout (362), 1 for at least one present with complete applicable records (684), and 2 for at least one unknown or inapplicable record (207). Code 2 takes precedence. Check cohort eligibility and alignment before creating the archive. The software cannot infer linkage from ratings.

## Scoring and uncertainty

For each person, retain items with a valid human rating at all three waves. The study required at least 13 such items. Each construct requires at least one retained item. Apply the same item set to both models, both conditions and all runs. Average the ratings within each construct, then subtract the person's mean across waves separately for the human and for each model, condition and run. The item sets for the four descriptive groups appear in `ITEMS` in the script.

- **Agreement** compares the two centered scores as below, at or above their respective personal means. Deviations within 1e-12 of zero count as ties. Average the paired indicators over runs and participants, then over waves for pooled values.
- **Independent-pairing reference** multiplies the human and model proportions for each category within each wave, sums over categories, and averages over waves. Subtract this reference from matched agreement to obtain the difference in percentage points.
- **Continuous error** uses the mean absolute error (MAE) and Nash–Sutcliffe efficiency (NSE). NSE is one minus the mean squared error divided by the mean squared centered human score. A prediction of zero deviation has NSE zero. Each resample needs positive human variation.
- **Paired condition differences** use History minus Current within each resample. A negative MAE difference indicates lower error with History.
- **Sex contrasts** use female minus male means by wave, on both the original 0–4 scale and the centered scale. The model contrast averages the three runs. Subtract the human contrast to obtain the error in that contrast.

Pointwise 95% intervals use the 2.5th and 97.5th percentiles of 2,000 bootstrap samples (seed 20261011). Resample whole participants with replacement within strata, keeping all waves, models, conditions and runs together. The overall and each sex-specific summary restart the generator at the same seed. Table S7 uses two independent streams from `SeedSequence(20261011).spawn(2)`, female first and male second, to draw multinomial counts within each sex and stratum. All contrasts retain the pairing between human and model results.

## Output checks

| CSV file | Rows | Contents |
| --- | ---: | --- |
| Table_S4_Current_Agreement.csv | 40 | Pooled and wave-specific Current agreement |
| Table_S4a_Current_Joint_Categories.csv | 90 | Three-by-three Current counts and percentages |
| Table_S5_Direction_Estimates.csv | 705 | Category shares, agreement, disagreement and History effects |
| Table_S6_Continuous_Estimates.csv | 360 | Pooled NSE, pooled and annual MAE, and paired differences |
| Table_S7_Sex_Contrasts.csv | 270 | Sex contrasts and model errors by wave |
| Matching_reference.csv | 60 | Matched, independent-pairing and excess agreement |
| Centered_results_by_run.csv | 60 | Agreement, MAE and NSE by run |

The number of rows above describes the output structure. The joint counts sum to nine times N for each model and construct. The diagonal percentage sum equals pooled Current agreement, up to rounding.

## The two later waves

Current and History share the same 2005 answers, so the main comparison between them uses 2007 and 2009. Each deviation still uses the person's mean across all three waves.

    python later_waves.py panel.npz Table_S6a_Later_Waves.csv

The output file `Table_S6a_Later_Waves.csv` has 40 rows covering 2007, 2009, both years together and all three waves. Tables S6a and S6c report selected estimates for 2007 and 2009 combined. MAE reduction is Current minus History. Agreement gain is History minus Current.

## Distributions and results by run

    python summarize.py panel.npz additional_tables

| CSV or JSON file | Rows | Contents |
| --- | ---: | --- |
| Distributions.csv | 75 | Percentiles of the deviations for the box plots in Figures 3 and 5 |
| Table_S8_Current_Distributions.csv | 45 | Mean, interval, SD and percentage at the personal mean |
| Observed_simulated.csv | 200 | Group means, sex differences and errors for original scores, deviations and changes |
| SQ3_By_run.csv | 480 | Sex differences for each run |
| Current_by_wave_and_run.csv | 90 | MAE and agreement by wave and run (Table S11a) |
| Table_S6a_Later_Waves.csv | 40 | Results for the later waves |
| Table_S6b_Later_Waves_by_Run.csv | 60 | The same results for each run |
| Minimum_scores.csv | 5 | Frequency of the lowest possible index score |
| binned.json | | Counts of paired deviations for Figure S1 |

In Table S4b, SD describes the spread of the participant deviations, pooled across runs for an LLM.

To calculate the results in Table S4e from the joint category counts, use only the Python standard library. The program expects the study sample of 1,253 participants and stops for any other size.

    python audit_above_mean.py --source Table_S4a_Current_Joint_Categories.csv --out table_s12_check.csv

## Two additional checks

    python extra_checks.py --input panel.npz --out extra_checks.csv

1. **Reliability of the survey scores (Table S1d).** Cronbach's alpha at each wave, and the reliability of change within individuals in a person by wave by item design (Cranford et al., 2006). This uses participants who answered every item of the measure at all three waves.
2. **The same person against other people (Table S9).** MAE, category agreement, the percentage of occasions above the personal mean that the model identified, and the correlation of the deviations. Each participant's reports are compared with the simulated answers for that participant, then with those for every other participant of the same recorded sex. The second value is the exact average over all such pairs, so it involves no random shuffling. The bootstrap uses the same draws as the main analysis.

## Variation within individuals

Table S4c describes how much scores vary within each person. It uses three scores per participant. For each participant, calculate the sample standard deviation over waves with a denominator of two. Average these standard deviations across participants within each run and then average the run estimates. The observed scores supply one reference per measure. They are not counted as new observations for each run. Table S4b, by contrast, reports the spread of deviations across people at a given wave.

    python within_person_sd.py --demo --out demo_sd.csv
    python within_person_sd.py --input panel.npz --out Table_S8a_Within_Person_SD.csv

The first command tests the procedure with synthetic inputs. The second requires the paired survey and LLM ratings. Use a fresh output file for each.

## Wave and group results within each run

The script run_details.py uses the same input arrays and scoring rules as reproduce.py. Supply a new output directory.

    python run_details.py --demo --out demo_run_tables
    python run_details.py --input panel.npz --out empirical_run_tables

The first command uses only synthetic inputs. The second requires the paired arrays described above. Table S11b complements S11a (Current_by_wave_and_run.csv) with History for each wave and run. The additional output by run counts scores above the personal mean in each run under Current. A separate output reports individual agreement for each sex, condition, run, and wave and for the three waves together. An empty yearly NSE entry means the study reports that statistic only across all three waves. SQ3_By_run.csv instead gives direct differences between the two groups.

## Panel checks

The input panel must already be linked by participant and screened for eligibility. The validator checks that each participant has at least 13 of the same 16 human survey items across all three waves and that the simulated ratings for the first wave match across conditions within each LLM and run. It rejects invalid inputs without changing the panel. Run the following command in the Code directory.

~~~sh
python -B test_eligibility.py
~~~

The check uses invented records with 12, 13, 15, and 16 common items. The original study panel contained 1,252 participants with 16 common items and one with 15. This input check does not alter the scoring or estimation procedure.

## Adjacent waves and individual items

With paired ratings, run_study.py also produces SQ3_Changes.csv and SQ3_Items.csv. The former covers two successive intervals and five scores. The latter uses each person's deviation from their own three-wave mean for each item. A missing survey rating at any wave excludes that person from the analysis of that item in every source and run. Each bootstrap draw retains the same participants as Table S7 and rescales the weights over the eligible participants. An empty group in any draw stops the calculation. Each LLM contrast subtracts the survey contrast within the same draw. The survey rows leave this last comparison blank.

## Table S7b and Table S8

The following paths refer to the output directory of run_study.py. For a local check using fictional inputs, run the demo from the Code directory first. No study data files are included.

For the first three rows of Table S7b, read Tables/Table_S7_Sex_Contrasts.csv. Select the 16-item index, scale original, and metric female_minus_male. Use the estimate for each wave, source and condition. The female and male means on the original scale answer a different question from the centered differences reported in S7.

For the last two rows, read Paper/SQ3_Changes.csv. Select Depressive symptoms. Within each source and condition, add the two female_estimate values for 2005-2007 and 2007-2009. Repeat for male_estimate. Each sum represents the 2009 mean minus the 2005 mean for that group. Round only the final estimates to three decimals. Do not add confidence limits.

Table S8 counts unchanged scores at any level. For each score, compare the same participant's three wave scores within each run. Calculate the percentage of participants with three identical scores and average the three percentages for each model and condition. Averaging the ratings across runs first would answer a different question. The following example uses fictional ratings only. Run it in the Code directory.

```python
import numpy as np
import reproduce as study

panel = study.synthetic_panel()
study.validate(panel)
def unchanged(scores):
    constant = np.ptp(scores, axis=-1) == 0
    return 100 * constant.mean(axis=0).mean()

for measure, items in study.ITEMS.items():
    human, models = study.scores(panel, items)
    print(measure, "Survey", round(unchanged(human[:, None, :]), 1))
    for model in study.MODELS:
        for condition in study.CONDITIONS:
            print(measure, model, condition, round(unchanged(models[model][condition]), 1))
```

Table S14 counts scores of zero on the original scale. Its input is Tables/Minimum_scores.csv. A zero deviation instead means that the score equals the person's own mean. Table S15 counts distinct input messages. Those messages cannot be recovered from the scores.
