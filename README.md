# CS9833 Final Project: Summaries as an Attack Surface

Yanwen Wang, Western University, Fall 2026.

Report title: *Summaries as an Attack Surface: Re-evaluating and Defending the MAD-CTI Multi-Agent Pipeline
for Dark-Web Threat Triage*.

The project extends the MAD-CTI paper (Shah and Madisetti, IEEE Access 2025). It re-implements the paper's
relevance pipeline from the official code on Claude models and ports it to the public DarkPT-BR corpus. It then
asks three questions. Does the multi-agent structure beat one call at equal compute? Does the summary
bottleneck cost accuracy? Can the author of a post make the pipeline drop it? It also proposes a defence, the
provenance cross-check (PXC).

| Folder | Content |
|---|---|
| `report/` | IEEE ComSoc report: `main.pdf`, LaTeX sources, `ref.bib` |
| `slides/` | Presentation: `main.pdf`, Beamer source, `speaker_script.md` |
| `code/` | All experiment code; `code/README.md` lists one command per result |
| `data/` | The exact train / dev / test splits (DarkPT-BR dataset II, CC BY 4.0, Miani et al., doi:10.17632/33kff5gb3h.1) |
| `results/` | Predictions, metrics, summaries, figures, and `cache/` with every API answer used |

Every table and figure can be rebuilt without an API key because all model answers are in `results/cache/`.
To rebuild the PDFs, run `pdflatex main && bibtex main && pdflatex main && pdflatex main` inside `report/` or
`slides/`.

The raw corpus file `dataset_II.csv` (24.3 MB) is not included. Download it from the link in `code/README.md`.
The splits in `data/` contain every post the experiments use.
