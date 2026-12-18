"""Offline entry point for the three person-centered survey questions."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

import paper_tables
import panel_results
import reproduce

HERE = Path(__file__).resolve().parent
FIGURES = ('3', '4', '5', '6', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'S9')


def approved_inputs(bundle, target):
    """Copy only pinned data. Never run code or use file names supplied by a data bundle."""
    pins = json.loads((HERE / "aggregate_sha256.json").read_text(encoding="utf-8"))
    for name, digest in pins.items():
        raw = (bundle / name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Unexpected data for {name}. Use the matching companion files.")
        path = target / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(raw)
    print(f"Verified {len(pins)} archived input files.")


def render(stage, output):
    """Render the thirteen analytical figures with the companion's layout checks."""
    root = stage / "Code"
    programs = (
        "aggregate_sha256.json",
        "plot_current.py",
        "plot_supplement.py",
        "axes_style.py",
        "SQ2/plot_sq2.py",
        "SQ3/plot_sq3.py",
    )
    for name in programs:
        shutil.copyfile(HERE / name, root / name)
    for script, arg in (
        ("plot_current.py", "current"),
        ("plot_supplement.py", "supplement"),
        ("SQ2/plot_sq2.py", "--paper-only"),
        ("SQ3/plot_sq3.py", None),
    ):
        subprocess.run([sys.executable, "-B", str(root / script)] + ([arg] if arg else []), cwd=stage, check=True)
    figures = output / "Figures"
    figures.mkdir()
    for number in FIGURES:
        for ext in ("png", "pdf", "svg"):
            name = f"Figure_{number}.{ext}"
            (path,) = stage.rglob(name)
            if not path.stat().st_size:
                raise ValueError(f"Empty {name}")
            shutil.copyfile(path, figures / name)
    # The manuscript used PDF pages at 400 dpi. The supplement used the native PNGs.
    import pymupdf

    word = output / "Word"
    word.mkdir()
    for number in FIGURES:
        stem = f"Figure_{number}"
        if number.startswith("S"):
            shutil.copyfile(figures / f"{stem}.png", word / f"{stem}.png")
        else:
            with pymupdf.open(figures / f"{stem}.pdf") as pdf:
                pdf[0].get_pixmap(dpi=400).save(word / f"{stem}.png")
    print("Rendered Figures 3–6 and S1–S9 (PNG, PDF, SVG) and Word images.")


def from_bundle(bundle, output, plots):
    with TemporaryDirectory() as scratch:
        stage = Path(scratch)
        approved_inputs(bundle, stage)
        tables = stage / "Tables"
        paper_tables.build(tables, output)
        for name, ref in (
            ("Table_S12", tables / "Table_S12_Above_Personal_Mean.csv"),
            ("SQ2_Estimates", stage / "Code/SQ2/data/SQ2_Estimates.csv"),
            ("SQ2_By_Run", stage / "Code/SQ2/data/SQ2_By_Run.csv"),
        ):
            compare_csv(output / "Paper" / f"{name}.csv", ref)
        if plots:
            render(stage, output)


def compare_csv(path, reference):
    """Match the full table, including labels, ordering, counts and paired intervals."""
    a, b = paper_tables.read(path), paper_tables.read(reference)
    if not b or len(a) != len(b) or a[0].keys() != b[0].keys():
        raise ValueError(f"Table structure differs for {path.name}")
    for i, (actual, expected) in enumerate(zip(a, b), start=2):
        for key, value in expected.items():
            if value == actual[key]:
                continue
            try:
                if abs(float(value) - float(actual[key])) <= 1e-10:
                    continue
            except (TypeError, ValueError):
                pass
            raise ValueError(f"Mismatch in {path.name} row {i}, column {key}")
    print(f"Verified {len(b)} rows of {path.name}")


def compare_json(a, b, key):
    if isinstance(b, dict):
        if not isinstance(a, dict) or set(a) != set(b):
            raise ValueError(f"Different object in {key}")
        for field in b:
            compare_json(a[field], b[field], f"{key}.{field}")
    elif isinstance(b, list):
        if not isinstance(a, list) or len(a) != len(b):
            raise ValueError(f"Different list in {key}")
        for i, (x, y) in enumerate(zip(a, b)):
            compare_json(x, y, f"{key}[{i}]")
    elif isinstance(b, (int, float)):
        if not isinstance(a, (int, float)) or not abs(a - b) <= 1e-10:
            raise ValueError(f"Numeric mismatch in {key}")
    elif a != b:
        raise ValueError(f"Mismatch in {key}")


def check_recalculation(output, bundle):
    """Compare an authorized recalculation to the immutable aggregate reference."""
    with TemporaryDirectory() as scratch:
        stage = Path(scratch)
        approved_inputs(bundle, stage)
        for path in sorted((stage / "Tables").glob("*.csv")):
            compare_csv(output / "Tables" / path.name, path)
        for path in sorted((stage / "Code").rglob("*.csv")):
            if path.name != reproduce.OUTPUTS["sex"]:  # Duplicate S7 in SQ3/data.
                compare_csv(output / "Paper" / path.name, path)
        for name in ("binned.json", "current_violins.json", "SQ2/data/Violin_Profiles.json"):
            src = stage / "Code" / name
            actual = output / "Paper" / src.name
            compare_json(
                json.loads(actual.read_text(encoding="utf-8")),
                json.loads(src.read_text(encoding="utf-8")),
                name,
            )
            print(f"Verified {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="Use fictional data.")
    mode.add_argument("--input", type=Path, help="Authorized local panel in NumPy format.")
    mode.add_argument(
        "--bundle", type=Path, help="Extracted study folder containing Tables/ and Code/."
    )
    parser.add_argument(
        "--check-against", type=Path, help="Check --input results against the study bundle."
    )
    parser.add_argument("--tables-only", action="store_true", help="Skip plots in --bundle mode.")
    parser.add_argument(
        "--out", type=Path, required=True, help="New directory. Existing paths are refused."
    )
    args = parser.parse_args()
    if args.tables_only and args.bundle is None:
        parser.error("--tables-only requires --bundle.")
    if args.check_against and args.input is None:
        parser.error("--check-against requires --input.")
    if not __debug__:
        parser.error("Run with Python assertions enabled for plot and data checks.")
    args.out.mkdir(parents=True, exist_ok=False)
    if args.bundle is not None:
        from_bundle(args.bundle, args.out, not args.tables_only)
        print(
            "Aggregate replay only. Participant-level bootstrap intervals were read from the archive."
        )
    else:
        if args.demo:
            print("Fictional participants only. Do not interpret as study results.")
            panel = reproduce.synthetic_panel()
        else:
            with np.load(args.input, allow_pickle=False) as f:
                panel = dict(f)
        panel_results.calculate(panel, args.out)
        if args.check_against:
            check_recalculation(args.out, args.check_against)
        print("Recalculated the paired estimates, bootstrap intervals and plot data.")
    print("Completed.")


if __name__ == "__main__":
    main()
