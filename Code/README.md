# Analysis code

## Run the examples

The scripts score responses for each participant and wave, calculate deviations from each person's three-wave mean, and compare the human survey with the simulations. They use previously generated ratings and never contact a language model. The examples generate fictional records in memory. No research records, credentials or network connection are needed to run them once the dependencies are installed.

Use Python with NumPy. The analysis was tested with Python 3.14 and NumPy 2.4.2. For plotting, see requirements.txt. Run these commands from the Code directory, choosing new output paths for each test.

    python reproduce.py --demo --out demo_tables
    python within_person_sd.py --demo --out demo_sd.csv
    python run_details.py --demo --out demo_run_tables

The first command writes seven tables for 72 fictional participants. The second calculates the average within-person standard deviation. The third reports estimates for each run. The examples share the first wave across conditions and include a missing survey rating. These outputs test the calculations only. They do not reproduce the empirical estimates.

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
| `gemma_current`, `gemma_history` | (N, 3, 3, 16) each | Same axes as the Qwen arrays. |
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

## Additional tables for the Current analyses

From the Code directory, use the same paired ratings with the following command.

    python export_by_wave.py panel.npz additional_tables

This writes Table_S8_Current_Distributions.csv (45 rows) and Current_by_wave_and_run.csv (90 rows). In Table S8, n is the number of participants, runs is the number of ratings per participant for a given measure and year, estimate is the mean deviation, and zero_pct is the percentage at the personal mean. SD describes the spread of the participant deviations, pooled across runs for an LLM. Table S9 combines Current MAE from Table S6 with the Current estimates in Matching_reference.csv. Table S10 is a reorganization of Centered_results_by_run.csv. Table S11a shows MAE and agreement from Current_by_wave_and_run.csv.

## Figures for Section 4.1

The following command takes only the accompanying aggregate files and creates a new directory.

    python plot_current.py plots

The two plots use the supplied distributions, observed ranges, cell counts and Tables S4 and S6. Each violin includes the full observed range for the indicated source and year. Figure 3B places mean absolute error on the left and category agreement on the right. Figure S1 pairs the two deviations for the same person and year. Font substitutions can change the layout. The reference plots use Arial.

## Additional analyses and figures

These individual plotting commands assume the Code and Tables folders from the companion data package are together. For a code-only checkout, use the root README and run_study.py instead. The manuscript supplement includes the source diagrams for Figures 1 and 2 separately. These are design illustrations.

    python audit_above_mean.py --out table_s12_check.csv
    python plot_supplement.py other_plots
    python SQ2/plot_sq2.py
    python SQ3/plot_sq3.py

The first command in this block rebuilds Table S12 from the aggregate counts in Table S4a with the Python standard library. The second draws Figures S2 and S3 with the style used in the article. The last two scripts generate Figure 4, Figures 5 and 6, and Figures S4 through S9. Figure S4 uses the original-scale estimates and intervals in Table_S7_Sex_Contrasts.csv. Figure S5 uses SQ3_Changes.csv and Figures S6–S9 use SQ3_Items.csv. Work from a fresh copy to avoid overwriting images. These scripts use archived aggregate estimates and violin profiles. They do not generate new LLM responses. The SQ3 copy of Table S7 matches the primary CSV. These figures use only the aggregate files provided here.

The printed values in Table 2 use the sign of an improvement. For MAE only, negate the history_minus_current estimate in Table S6 and reverse and negate the two endpoints. The change in agreement in Table S5 uses percentage points. The Current agreement table can be joined to other files using the short model name. In the distribution file, the corresponding labels are Qwen 3.8 and Gemma 4.

The original model generation required local software and participant data. The supplementary examples illustrate the prompt structure with placeholders. A user cannot regenerate the original participant-level ratings from these examples.

## Variation within individuals

Table S8a gives a descriptive check of the study's central finding. It uses three scores per participant. For each participant, calculate the sample standard deviation over waves with a denominator of two. Average these standard deviations across participants within each run and then average the run estimates. The observed scores supply one reference per measure. They are not counted as new observations for each run. Table S8, by contrast, reports the spread of deviations across people at a given wave.

    python within_person_sd.py --demo --out demo_sd.csv
    python within_person_sd.py --input panel.npz --out Table_S8a_Within_Person_SD.csv

The first command tests the procedure with synthetic inputs. The second requires the paired survey and LLM ratings. Use a fresh output file for each.

## Wave and group results within each run

The script run_details.py uses the same input arrays and scoring rules as reproduce.py. Supply a new output directory.

    python run_details.py --demo --out demo_run_tables
    python run_details.py --input panel.npz --out empirical_run_tables

The first command uses only synthetic inputs. The second requires the paired arrays described above. Table S11b complements S11a (Current_by_wave_and_run.csv) with History for each wave and run. Table S12a counts scores above the personal mean in each run under Current. Table S13 reports individual agreement for each sex, condition, run, and wave and for the three waves together. An empty yearly NSE entry means the study reports that statistic only across all three waves. The file Code/SQ3/data/SQ3_By_run.csv instead gives direct differences between the two groups.

For Table 2, average improvement across the three runs within each measure, LLM and metric in SQ2/data/SQ2_By_Run.csv. The MAE entry uses Current minus History. For category agreement in percentage points and for NSE, a larger value of History minus Current indicates an improvement.

## Panel checks

The input panel must already be linked by participant and screened for eligibility. The validator checks that each participant has at least 13 of the same 16 human survey items across all three waves and that the simulated ratings for the first wave match across conditions within each LLM and run. It rejects invalid inputs without changing the panel. Run the following command in the Code directory.

~~~sh
python -B test_eligibility.py
~~~

The check uses invented records with 12, 13, 15, and 16 common items. The original study panel contained 1,252 participants with 16 common items and one with 15. This input check does not alter the scoring or estimation procedure.

## Adjacent waves and individual items

With paired ratings, run_study.py also produces SQ3_Changes.csv and SQ3_Items.csv. The former covers two successive intervals and five scores. The latter uses each person's deviation from their own three-wave mean for each item. A missing survey rating at any wave excludes that person from the analysis of that item in every source and run. Each bootstrap draw retains the same participants as Table S7 and rescales the weights over the eligible participants. An empty group in any draw stops the calculation. Each LLM contrast subtracts the survey contrast within the same draw. The survey rows leave this last comparison blank.
