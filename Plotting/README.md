# Plotting the manuscript figures

This code archive includes the plotting routines used for the manuscript. No empirical inputs are distributed. The scripts require existing summaries with the original layout. Some verify input hashes. A demo run of the analysis cannot supply these files. References to supplied files in source comments describe the authors' working directory only.

| Figure | Script | Scope |
|---|---|---|
| 1 and 2 | None | Design illustrations |
| 3–8 | graphdata.py, draw_main.py | Same-wave information, earlier reports and comparisons by sex |
| S1 | draw_s1.py | Paired deviations |
| S2, S3 | draw_s2_s3.py | Accuracy and errors in sex differences |
| S4, S5 | draw_s4_s5.py, supplement_changes.py | Original scores and differences in change |
| S6–S9 | draw_items.py | Item comparisons by sex |

For authorized local work, these are the expected input locations. The numerical prefixes are internal filenames, not current table citations.

- `Plotting/code/data/binned.json`
- `Plotting/code/data/Distributions.csv`
- `Plotting/code/data/Observed_simulated.csv`
- `Plotting/code/data/SQ3_Changes.csv`
- `Plotting/code/data/SQ3_Items.csv`
- `Plotting/code/data/Survey_by_sex.csv`
- `Plotting/code/data/Table_S4_Current_Agreement.csv`
- `Plotting/code/data/Table_S6_Continuous_Estimates.csv`
- `Plotting/code/data/Table_S7_Sex_Contrasts.csv`
- `Tables/Table_S11b_History_by_wave_and_run.csv`
- `Tables/Table_S4_Current_Agreement.csv`
- `Tables/Table_S6_Continuous_Estimates.csv`
- `Tables/Table_S6a_Later_Waves.csv`
- `Tables/Table_S7_Sex_Contrasts.csv`
- `Tables/Table_S8b_Deviations.csv`

From the root directory, with those inputs in place, run the following commands. The code writes to `Plotting/code/figures`. The final command checks the 2005–2009 contrast for depressive symptoms. The figures use Arial on Windows. For supplementary figures the manuscript PNGs are rasterized from PDF at 324 dpi.

    python -B -X utf8 Plotting/code/graphdata.py
    python -B -X utf8 Plotting/code/draw_main.py
    python -B -X utf8 Plotting/code/draw_s1.py
    python -B -X utf8 Plotting/code/draw_s2_s3.py
    python -B -X utf8 Plotting/code/draw_s4_s5.py
    python -B -X utf8 Plotting/code/draw_items.py
    python -B -X utf8 Plotting/code/check_sex_changes.py
