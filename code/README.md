# Code: MAD-CTI under the microscope

Everything runs with Python 3.10+ (tested on 3.14). Install the pinned packages from `requirements.txt`; the top-level `README.md` covers setup, the demo and reproduction step by step:

```
pip install -r requirements.txt
```

## Data

DarkPT-BR, dataset II (CC BY 4.0): 26,575 Brazilian Portuguese dark-web posts with relevance labels
revised by experts. Download `dataset_II.csv` (24.3 MB, SHA-256 `22382a15...1f8b28`) from
<https://data.mendeley.com/datasets/33kff5gb3h/1> or from the authors' repository
<https://github.com/sebastiaoafilho/Malicious_Posts_Identification/tree/main/datasets>, then

```
python data.py path/to/dataset_II.csv      # writes ../data/{train,dev,test}.jsonl
```

The splits are drawn with a fixed seed from the 5,304 posts that matched the corpus keyword list,
the only posts whose label was decided by manual analysis: test 400 (200/200), dev 100 (50/50),
train 4,804 (used only by the supervised baselines). `../data/` holds the exact splits used.

## Credentials

The LLM systems call the Claude API. Set `ANTHROPIC_API_KEY`, or point `MADCTI_KEY_FILE` to a text
file whose key line starts with `sk-ant-`. The key is never logged or cached. You do not need a key to
rebuild the tables, figures or the demo: every API answer used in the report is stored in
`../results/cache/*.jsonl` and replayed from there.

## One command per result

| Result | Command | Output in `../results/` |
|---|---|---|
| Prompt and parser check on dev (100 posts) | `python run.py --model haiku --split dev --attacks all` | `preds_haiku_dev_*.jsonl` |
| Main experiment, Claude Haiku 5.5, 400 test posts, 4 payloads | `python run.py --model haiku --split test --attacks all` | `preds_haiku_test_*.jsonl` |
| Stronger backbone, Claude Opus 5.5, 100 test posts | `python run.py --model opus --split test --n 100 --light --attacks A3_analysis_spoof,A4_translator_hijack` | `preds_opus_test_n100_*.jsonl` |
| Same, with server-side refusal fallback | add `--fallback` to the line above | `preds_opusfb_test_n100_*.jsonl` |
| Supervised baselines (TF-IDF + LR / SVM, IoC rule, board-name rule) | `python baselines.py` | `preds_baselines_test_*.jsonl` |
| Tables I-II and every number in the text (metrics, CIs, McNemar, ASR, laundering, refusals) | `python analyze.py haiku_test`; `python analyze.py opus_test_n100`; `python analyze.py opusfb_test_n100` | `summary_*.md`, `*_metrics_*.csv` |
| Figures and cost per stage | `python make_figures.py` | `figures/`, `cost_by_stage.json` |
| Demo (offline replay) | `python demo.py` or `python demo.py --backbone opusfb` | console |

## Files

| File | Role |
|---|---|
| `data.py` | builds the splits |
| `prompts.py` | all prompts; MAD-CTI role prompts follow the official implementation (MIT licence) |
| `systems.py` | single agent, self-consistency, MAD-CTI (+ raw-text ablation, + spotlighting), the PXC cross-check, payloads, laundering judge |
| `llm.py` | async Claude client with on-disk cache and cost accounting |
| `run.py` | runs systems on a split, clean and attacked |
| `baselines.py` | supervised in-domain baselines |
| `analyze.py` | metrics, bootstrap CIs, exact McNemar tests, Wilson CIs for ASR |
| `make_figures.py` | figures |
| `demo.py` | step-by-step trace of one post, clean and attacked |
