"""Run every calculation for the article on one panel. Makes no model calls.

    python run_study.py --demo --out demo
    python run_study.py --input /secure/panel.npz --out results
"""

import argparse
import csv
from pathlib import Path

import numpy as np

import extra_checks
import paper_tables
import reproduce
import run_details
import sq3_details
import summarize
import within_person_sd


def calculate(panel, output):
    """Write the statistical tables to Tables/ and the article tables to Paper/."""
    source, paper = output / "Tables", output / "Paper"
    reproduce.save(reproduce.calculate(panel), source)
    for name, rows in run_details.tables_by_run(panel).items():
        paper_tables.write(source / name, rows)
    paper_tables.write(source / "Table_S8a_Within_Person_SD.csv", within_person_sd.summarize(panel))
    summarize.summaries(panel, source)
    paper_tables.build(source, output)
    sq3_details.build(panel, paper)
    models = [name.lower() for name in reproduce.MODELS]
    fields = ["source", "measure", "statistic", "estimate", "ci_low", "ci_high"]
    with (paper / "Extra_checks.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(extra_checks.run(panel, models))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="Use invented data only.")
    mode.add_argument("--input", type=Path, help="Path to a local NumPy .npz panel.")
    parser.add_argument("--out", type=Path, required=True, help="New output directory.")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Select a new output directory to preserve existing files.")
    if args.demo:
        print("INVENTED DATA. These numbers have no empirical meaning.")
        panel = reproduce.synthetic_panel()
    else:
        with np.load(args.input, allow_pickle=False) as stored:
            panel = dict(stored)
    calculate(panel, args.out)


if __name__ == "__main__":
    main()
