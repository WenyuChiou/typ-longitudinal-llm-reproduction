# Symptom fluctuations in the Taiwan Youth Project

**[Read the preprint (v2)](https://doi.org/10.31234/tw682_v2) · [Find a figure or table](docs/paper-guide.md) · [Analysis](Code/README.md) · [Plotting](Plotting/README.md)**

Can a language model tell when someone's symptoms are more or less severe than usual? We compared Qwen 3.8 and Ministral 3 with the self-reports of 1,253 participants surveyed in 2005, 2007 and 2009. Each person's own average across the three surveys serves as the reference.

| Research question | Main figures | Analysis |
| --- | --- | --- |
| **SQ1** · How well do the models reproduce individual fluctuations using information from the same survey wave? | [3–4](docs/paper-guide.md#sq1) | [Fluctuations and agreement](Code/reproduce.py) |
| **SQ2** · Does adding earlier life events improve the estimates? | [5–6](docs/paper-guide.md#sq2) | [Current vs. History](Code/later_waves.py) |
| **SQ3** · Do the models reproduce differences between female and male participants over time? | [7–8](docs/paper-guide.md#sq3) | [Group comparisons](Code/sq3_details.py) |

## Quick start

Run the following from the repository root in a fresh Python 3.14 environment. The demo generates 72 fictional participants locally. It makes no model calls.

```sh
python -m pip install -r requirements.txt
python Code/run_study.py --demo --out demo
```

Open `demo/Tables/` for summaries and `demo/Paper/` for selected comparisons. Choose a new output directory for each run. To run the tests, use `python -m unittest discover -s Code`.

## Data access

This repository contains code and documentation only. Obtain the survey files directly from SRDA for [2005](https://doi.org/10.6141/TW-SRDA-C00238_3-2), [2007](https://doi.org/10.6141/TW-SRDA-C00272_2-2) and [2009](https://doi.org/10.6141/TW-SRDA-D00124_1-2).

Reproducing the reported estimates also requires the original model responses. We do not distribute participant records, prompts, model responses or plotting inputs. See the [input specification](Code/README.md#use-a-separate-panel) to analyze your own paired ratings.

## Citation

**APA 7**

Chiou, W., & Chiou, H. (2026). *Evaluating how well large language models reproduce within-person symptom fluctuations in a longitudinal survey* [Preprint]. PsyArXiv. [https://doi.org/10.31234/tw682](https://doi.org/10.31234/tw682)

<details>
<summary>BibTeX</summary>

```bibtex
@misc{chiou2026tw682,
  author    = {Chiou, Wenyu and Chiou, Hawjeng},
  title     = {Evaluating How Well Large Language Models Reproduce Within-Person Symptom Fluctuations in a Longitudinal Survey},
  year      = {2026},
  publisher = {PsyArXiv},
  note      = {Preprint},
  doi       = {10.31234/tw682},
  url       = {https://www.psyarxiv.org/preprint/tw682}
}
```

</details>

To cite the exact version used for the figures and tables in this repository, use the **version 2 DOI** [https://doi.org/10.31234/tw682_v2](https://doi.org/10.31234/tw682_v2).

## License

The [MIT License](LICENSE) covers the authors’ original Python code only. [Data terms and version history](docs/paper-guide.md#access-and-version-history)
