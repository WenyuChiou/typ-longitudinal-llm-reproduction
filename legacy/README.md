# Longitudinal symptom survey simulation

> Earlier version, kept for historical reference. It used Gemma 4 and is not part of the article. The current analysis is in `Code/`.

Analysis and figure code for a longitudinal study of psychological symptom reports. The study compares three waves of human questionnaire responses with Qwen and Gemma responses generated using current-wave information, with or without earlier experience reports. The code evaluates group means and changes, individual score and change errors, and change-direction agreement.

## Install and test

Use Python 3.11 or later. The archived charts were rendered with Matplotlib 3.10.7 and Arial.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python run.py --demo --output demo-sensitivity
```

The demo uses synthetic responses. The code reads local files and performs offline statistics and rendering.

## Authorized inputs

The Taiwan Youth Project public-use releases can be requested from the Survey Research Data Archive, Academia Sinica. Relevant releases are [2005](https://srda.sinica.edu.tw/search/metadata/detail/C00238_3), [2007](https://srda.sinica.edu.tw/search/metadata/detail/C00272_2), and [2009](https://srda.sinica.edu.tw/search/metadata/detail/D00124_1). Follow the archive’s terms. The article supplement documents question mappings and fixed local model settings. Keep participant and generated-response files in authorized local storage.

The sensitivity-analysis input is an NPZ with exactly these numeric arrays.

| Array | Shape and content |
|---|---|
| `human` | `(people, 3, 16)`, item ratings 0–4 or NaN, waves ordered 2005, 2007, 2009 |
| `generated` | `(2, 2, repetitions, people, 3, 16)`, the same item scale and order, Qwen then Gemma and Current then History, with shared 2005 responses |
| `weights` | `(draws, people)`, paired whole-person bootstrap resample counts with the original subject and stratum order |
| `band` | Scalar stability half-width in score units. The study fixed it at 0.11387732477239512. |

The article used 1,253 linked participants, three repetitions, and 2,000 stratified bootstrap draws. The supplemental analyses keep the same participants, the common item set for each participant, and the shared first-wave model responses. The original profile-to-array preparation requires data and model records covered by the applicable access conditions.

## Run the primary comparisons

```sh
python export_primary.py --demo --output demo-primary
python export_primary.py --input /path/to/authorized-arrays.npz --output local-primary
```

The exporter writes `primary_estimates.csv`, `history_contrasts.csv`, and `run_metadata.json`. For the main estimates it also accepts input without the `weights` array, in which case it returns point estimates. To rebuild the bootstrap count matrix from aligned stratum labels, call `primary_analysis.stratified_counts(strata, draws=2000, seed=20261011)`. The original order of participants and ordering of stratum labels must be preserved. The supplement specifies how the strata were defined.

The public source covers analysis and plotting from scored inputs. The supplement documents questionnaire assembly and the fixed generation settings. The original score extraction and questionnaire-generation workflows require the archived materials and authorized local transcripts.

## Run sensitivity checks

```sh
python run.py --input /path/to/authorized-arrays.npz --output local-sensitivity
python check_reference.py local-sensitivity/sensitivity_estimates.csv /path/to/Supplementary_Tables
```

See each script's `--help` for arguments. The reference check compares the corresponding metrics at the original precision. Table S8 retains several legacy item-group diagnostics. The check uses shared definitions and does not treat the legacy item groupings as the four named symptom groups in the article.

## Reproduce quantitative displays

```sh
python plot_figures.py /path/to/Supplementary_Tables rendered-figures
```

The default command reads Tables S5–S8 and renders Figures 3–7 and S1–S4. To render Figure 2, also provide Table S4 and pass `--arrays /path/to/authorized-arrays.npz`. The script checks the participant-score means and standard deviations against Table S4 before plotting. The manuscript supplies the Figure 1 workflow schematic separately.

The repository contains code and synthetic tests. It does not contain respondent records, generated individual responses, survey instruments, model weights, or reviewer files.
