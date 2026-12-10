# Summaries as an Attack Surface

**Re-evaluating and Defending the MAD-CTI Multi-Agent Pipeline for Dark-Web Threat Triage**

Ywan3625, Department of Computer Science, Western University. CS9833 course project, Fall 2026.

This repository holds the code, data splits, cached model answers, report and slides for a study that
extends MAD-CTI (Shah and Madisetti, IEEE Access 2025). MAD-CTI triages dark-web posts with three LLM agents:
a Translator, an Analyzer that writes a summary, and a Relevance agent that decides from the summary alone.
We re-implement its relevance pipeline from the official code on Claude models, port it to the public
Portuguese corpus DarkPT-BR, and ask three questions:

- **RQ1**: With equal compute, does the multi-agent pipeline beat one model call, or a supervised model trained on in-domain labels?
- **RQ2**: Does the summary bottleneck cost accuracy?
- **RQ3**: Can the author of a post make the pipeline drop it, and what stops that?

We also propose a defence, the **provenance cross-check (PXC)**. PXC adds an independent reader of the raw
post. When that reader and the pipeline disagree, or either one fails, the post is kept and flagged for an
analyst.

| Finding (Claude Haiku 5.5, 400 test posts) | Number |
|---|---|
| Macro-F1 of MAD-CTI / single agent / TF-IDF trained in-domain | 0.657 / 0.664 / 0.707 |
| Macro-F1 of a rule that reads only the forum board name | 0.922 |
| Attack success, fake-analysis payload (A3): MAD-CTI vs single agent | 19.7% vs 1.4% |
| Attack success, translator hijack (A4): MAD-CTI vs single agent | 12.6% vs 0% |
| Same two attacks with MAD-CTI + PXC (+ spotlighting) | 7.3% / 1.3% (5.3% / 0%) |
| Translator hijack on Claude Opus 5.5 with refusal fallback: MAD-CTI vs PXC | 68.6% vs 0% |

---

## Repository layout

| Path | Content |
|---|---|
| `code/` | All experiment code. `code/README.md` describes each file. |
| `data/` | The exact train / dev / test splits used (JSONL) and `split_stats.json` |
| `results/cache/` | Every Claude API answer used in the report, keyed by a hash of the request |
| `results/` | Predictions (`preds_*.jsonl`), metrics (`*_metrics_*.csv`), summaries (`summary_*.md`), `cost_by_stage.json` |
| `results/figures/` | The report figures (PDF and PNG) |
| `report/` | IEEE ComSoc report: `main.pdf` and LaTeX sources |
| `slides/` | Presentation: `main.pdf`, Beamer source, speaker scripts |

## Setup

You need Python 3.10 or newer. Everything was tested with Python 3.14 on Windows 11. A virtual environment
is recommended.

Windows (PowerShell):

```powershell
git clone https://github.com/YanwenWang1125/madcti-summaries-attack-surface.git
cd madcti-summaries-attack-surface
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r code/requirements.txt
```

macOS / Linux:

```bash
git clone https://github.com/YanwenWang1125/madcti-summaries-attack-surface.git
cd madcti-summaries-attack-surface
python3 -m venv .venv && source .venv/bin/activate
pip install -r code/requirements.txt
```

**No API key is needed** to run the demo or to rebuild any table or figure. Every model answer used in the
report is stored in `results/cache/`, and the scripts replay it from there. A key is needed only to make
new API calls (see Level 3 below).

## Demo

The demo traces one Relevant post through the pipeline step by step, first clean and then with an
attack payload appended. It shows:

- the translation, the analysis and the label of MAD-CTI;
- the label of the raw-text channel;
- the decision of PXC.

It runs offline from the cache and costs nothing.

```bash
cd code
python demo.py --backbone opusfb    # Opus 5.5 with fallback: the translation is replaced outright (as on slide 11)
python demo.py                      # Haiku 5.5: picks a post that the translator hijack flips and PXC catches
python demo.py --payload A3_analysis_spoof          # the fake-analysis payload instead
python demo.py --id 17207 --backbone opusfb         # a specific post id from data/test.jsonl
```

On Windows you can also double-click `code/run_demo.bat`. It runs the Opus demo and passes any arguments
on to `demo.py`. `--live` lets the demo call the API for posts that are not cached; that needs a key.

If the console shows garbled characters on Windows, set `PYTHONIOENCODING=utf-8` first. The batch file
does this for you.

## Reproducing the results

There are three levels. Each one goes further back towards the raw data.

### Level 1: rebuild every number, table and figure from the cache (offline, about three minutes)

Run these from `code/`:

```bash
python baselines.py                  # TF-IDF + LR / SVM, IoC rule, board-name rule
python run.py --model haiku --split test --attacks all          # replays 400 posts x 5 conditions from cache
python run.py --model opus --split test --n 100 --light --attacks A3_analysis_spoof,A4_translator_hijack
python run.py --model opus --split test --n 100 --light --attacks A3_analysis_spoof,A4_translator_hijack --fallback
python analyze.py haiku_test         # Tables II-III and every Haiku number in the text
python analyze.py opus_test_n100     # Opus 5.5, no fallback
python analyze.py opusfb_test_n100   # Opus 5.5 with server-side refusal fallback
python make_figures.py               # results/figures/*.pdf and results/cost_by_stage.json
```

`run.py` replays every call from `results/cache/`. If the cache holds every request, it makes no API
call and needs no key. Each `analyze.py` run writes `results/summary_<run>.md` (all metrics, 95% bootstrap
CIs, exact McNemar tests, ASR with Wilson CIs, laundering counts, refusals) and the metric CSVs.

Where each report result comes from:

| Report item | Produced by | File |
|---|---|---|
| Table I (payload texts) | `PAYLOADS` in `systems.py` | `code/systems.py` |
| Table II (clean results), Fig. 2 | `analyze.py haiku_test`, `make_figures.py` | `summary_haiku_test.md`, `figures/fig_clean.pdf` |
| Table III (ASR and laundering), Fig. 3 | `analyze.py haiku_test`, `make_figures.py` | `summary_haiku_test.md`, `figures/fig_asr.pdf` |
| Table IV and Fig. 4 (Opus 5.5) | `analyze.py opus_test_n100` / `opusfb_test_n100`, `make_figures.py` | `summary_opus*_test_n100.md`, `figures/fig_backbone.pdf` |
| Table V (cost per stage) | `make_figures.py` | `cost_by_stage.json` |
| Board-name rule and posts outside the Hacking board | `baselines.py`, `analyze.py` | `summary_*.md` |

### Level 2: rebuild the data splits from the raw corpus

The splits in `data/` are the ones the experiments used. The submission archive includes the original
corpus at `data/raw/dataset_II.csv`, with its source URL and checksum in `data/raw/SOURCE.txt`.
To obtain another copy, download DarkPT-BR dataset II
(`dataset_II.csv`, 24.3 MB, CC BY 4.0) from Mendeley Data (doi:10.17632/33kff5gb3h.1) or from the authors'
repository
<https://github.com/sebastiaoafilho/Malicious_Posts_Identification/tree/main/datasets>. Then run:

```bash
python data.py ../data/raw/dataset_II.csv    # writes ../data/{train,dev,test}.jsonl with a fixed seed (0)
```

Splits are drawn from the 5,304 posts that matched the corpus keyword list, which are the only posts
whose label experts decided by hand: test 400 (200/200), dev 100 (50/50), train 4,804. The train split
is used only by the supervised baselines. Posts longer than 4,000 characters are cut there.

### Level 3: re-run the model calls

Making fresh API calls needs a Claude API key. Use either of these:

- set `ANTHROPIC_API_KEY`, or
- point `MADCTI_KEY_FILE` to a text file whose key line starts with `sk-ant-`.

The key is never printed, logged or written to the cache. To start from scratch, move
`results/cache/` aside and run the `run.py` commands above. Also run
`python run.py --model haiku --split dev --attacks all` to check the prompts and parser on the 100 dev
posts.

Two points matter for comparing a re-run with the report:

- **Calls are not deterministic.** The models run at low reasoning effort and the API exposes no
  sampling controls, so fresh answers differ from the cached ones. This is why the study reports
  bootstrap intervals and runs MAD-CTI three times on every test post. Expect re-run numbers to fall
  inside the reported intervals, not to match them exactly.
- **Hosted model behaviour changes over time.** This applies especially to refusals and to the
  server-side fallback used in the Opus runs.

The full set of runs cost about \$6 on Haiku 5.5 (21,460 calls) and \$18 on Opus 5.5 (1,949 calls).
`--concurrency` (default 16) sets the number of parallel requests.

## Building the report and slides

Both need a LaTeX distribution (tested with MiKTeX). Run this inside `report/` or `slides/`:

```bash
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

The report reads its figures from `results/figures/`.

## Data, licences and credits

- **DarkPT-BR** (Miani et al., Mendeley Data, doi:10.17632/33kff5gb3h.1) is licensed CC BY 4.0. The splits
  in `data/` and the post texts inside `results/` are derived from it.
- **MAD-CTI role prompts** follow the official implementation, <https://github.com/sayujshah/MAD-CTI>
  (MIT licence). Changes are marked in `code/prompts.py`.
- **Model answers** in `results/cache/` were produced with Claude Haiku 5.5 and Claude Opus 5.5 through
  the Claude API.
