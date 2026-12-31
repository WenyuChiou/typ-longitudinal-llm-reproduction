"""Check aggregate 2005 to 2009 changes for depressive symptoms. Python 3."""
from pathlib import Path
import csv, math
BASE=Path(__file__).resolve().parent
(BASE/"figures").mkdir(exist_ok=True)
def rows(name):
    with (BASE/'data'/name).open(encoding="utf-8-sig",newline="") as f:
        return [r for r in csv.DictReader(f) if r["construct"]=="Depressive symptoms"]
changes=rows("SQ3_Changes.csv")
levels=rows("Table_S7_Sex_Contrasts.csv")
pairs=[("Human survey","observed"),("Qwen","current"),("Qwen","history"),
       ("Ministral","current"),("Ministral","history")]
def match(r):
    return (r["source"],r["condition"])==key
def close(a,b):
    if not math.isclose(a,b,rel_tol=0,abs_tol=1.e-8):
        raise ValueError(f"Aggregate discrepancy for {key}: {a} != {b}")
values=[]
for key in pairs:
    parts=sorted([r for r in changes if match(r)],key=lambda r:r["first"])
    if [(r["first"],r["last"]) for r in parts]!=[("2005","2007"),("2007","2009")]:
        raise ValueError(f"Unexpected interval coverage for {key}")
    df,dm,dd=(sum(float(r[col]) for r in parts) for col in
              ["female_estimate","male_estimate","female_minus_male_estimate"])
    close(df-dm,dd)
    differences=[r for r in levels if match(r) and r["metric"]=="female_minus_male"]
    scales=set(r["scale"] for r in differences)
    if scales != {"original", "centered"}:
        raise ValueError(f"Missing original or centered estimates for {key}")
    for scale in scales:
        pts=sorted([r for r in differences if r["scale"]==scale],key=lambda r:r["wave"])
        if [r["wave"] for r in pts]!=["2005","2007","2009"]:
            raise ValueError(f"Unexpected years for {key}")
        series=[float(r["estimate"]) for r in pts]
        close(series[2]-series[0],dd)
        for i in range(2):
            close(series[i+1]-series[i],float(parts[i]["female_minus_male_estimate"]))
    values.append([*key,df,dm,dd])
with (BASE/"figures"/"Depressive_symptoms_2005_2009.csv").open("w",encoding="utf-8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["source","condition","female_change","male_change","change_in_female_minus_male"])
    writer.writerows(values)
for row in values:
    print(*row[:2],*(f"{x:+.3f}" for x in row[2:]))
print("All five comparisons agree on both scales. These are point estimates only.")
