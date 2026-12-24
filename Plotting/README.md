# Redraw the figures from aggregate estimates

These programs read aggregate tables only. The tables are part of the article's supplementary files and are not in this repository. Each program that checks its input stops when a file differs from the one used for the article.

Place the files as follows before running the programs.

- `Tables/Table_S6a_Later_Waves.csv` in the project root
- `Plotting/code/data/` with `Agreement.csv`, `Distributions.csv`, `Observed_simulated.csv`, `SQ3_Changes.csv`, `SQ3_Items.csv`, `Table_S4_Current_Agreement.csv`, `Table_S6_Continuous_Estimates.csv`, `Table_S7_Sex_Contrasts.csv` and `binned.json`

Run these commands from the Plotting directory. The figures go to `code/figures`.

    python -m pip install -r requirements.txt
    python -X utf8 code/draw_sq1.py
    python -X utf8 code/draw_sq2.py
    python -X utf8 code/draw_sq3.py
    python -X utf8 code/draw_s1.py
    python -X utf8 code/draw_s2_s3.py
    python -X utf8 code/draw_s4_s5.py
    python -X utf8 code/draw_items.py

| Program | Figures | Scope |
| --- | --- | --- |
| draw_sq1.py | 3, 4 | Same-wave information, three waves |
| draw_sq2.py | 5, 6 | Current and History in 2007 and 2009 |
| draw_sq3.py | 7, 8 | Survey differences by sex and their simulated counterparts |
| draw_s1.py | S1 | Counts of pairs of deviations |
| draw_s2_s3.py | S2, S3 | Agreement and error by wave, errors in sex differences |
| draw_s4_s5.py | S4, S5 | Sex differences in scores and in changes between consecutive waves |
| draw_items.py | S6 to S9 | Differences by sex for each of the 16 items |

The authors used Python 3.14.0, Matplotlib 3.10.7 and NumPy 2.4.2 on Windows with Arial. Without Arial the programs use DejaVu Sans, which is wider. Figures 7, 8 and S5 then stop with a layout error because some labels no longer fit.

Figures 1 and 2 describe the design and contain no calculations. Redrawing a figure does not recompute its confidence intervals.
