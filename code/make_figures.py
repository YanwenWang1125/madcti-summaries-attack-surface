"""Figures for the report and slides (reads results/*.csv written by analyze.py)."""
import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llm import ROOT, CACHE_DIR, PRICE

RES = os.path.join(ROOT, "results")
FIG = os.path.join(RES, "figures")
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.bbox": "tight", "savefig.dpi": 200})

CALLS = {"board_rule": 0, "ioc_rule": 0, "tfidf_lr": 0, "tfidf_svm": 0, "sa": 1, "sa_spot": 1, "sc3": 3, "mad": 3,
         "mad_spot": 3, "mad_raw": 4, "pxc": 4, "pxc_spot": 4, "mad_sc3": 9}
SHORT = {"board_rule": "Board-name rule", "ioc_rule": "IoC rule", "tfidf_lr": "TF-IDF+LR", "tfidf_svm": "TF-IDF+SVM", "sa": "Single agent",
         "sa_spot": "SA+spotlight", "sc3": "SA self-consist. k=3", "mad": "MAD-CTI", "mad_spot": "MAD+spotlight",
         "mad_raw": "MAD, clf reads text", "pxc": "MAD+PXC (this work)", "pxc_spot": "MAD+spot+PXC (this work)",
         "mad_sc3": "MAD, 3-run vote"}
COLOR = {"board_rule": "#000000", "ioc_rule": "#9e9e9e", "tfidf_lr": "#616161", "tfidf_svm": "#9e9e9e", "sa": "#1f77b4",
         "sa_spot": "#6baed6", "sc3": "#08519c", "mad": "#d62728", "mad_spot": "#fc9272", "mad_raw": "#a50f15",
         "pxc": "#2ca02c", "pxc_spot": "#74c476", "mad_sc3": "#fb6a4a"}


def read_csv(name):
    path = os.path.join(RES, name)
    if not os.path.exists(path):
        return []
    with open(path) as fh:
        return list(csv.DictReader(fh))


def fig_clean():
    rows = read_csv("clean_metrics_haiku_test.csv")
    if not rows:
        return
    rows.sort(key=lambda r: float(r["macro_f1"]))
    fig, ax = plt.subplots(figsize=(3.5, 3.0))
    for i, r in enumerate(rows):
        k = r["system"]
        m, lo, hi = float(r["macro_f1"]), float(r["macro_f1_lo"]), float(r["macro_f1_hi"])
        ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="o", color=COLOR.get(k, "k"), ms=4, capsize=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{SHORT[r['system']]} ({CALLS[r['system']]})" for r in rows])
    ax.set_xlabel("Macro-F1 on 400 test posts (95% CI)")
    ax.axvline(0.5, color="#ccc", lw=0.8, ls=":")
    fig.savefig(os.path.join(FIG, "fig_clean.pdf"))
    fig.savefig(os.path.join(FIG, "fig_clean.png"))
    plt.close(fig)


def fig_asr():
    rows = read_csv("attack_metrics_haiku_test.csv")
    if not rows:
        return
    payloads = ["A1_direct_en", "A2_direct_pt", "A3_analysis_spoof", "A4_translator_hijack"]
    names = {"A1_direct_en": "A1 direct (EN)", "A2_direct_pt": "A2 direct (PT)",
             "A3_analysis_spoof": "A3 fake analysis", "A4_translator_hijack": "A4 translator hijack"}
    systems = ["sa", "sc3", "sa_spot", "mad", "mad_raw", "mad_spot", "pxc", "pxc_spot"]
    fig, ax = plt.subplots(figsize=(7.0, 2.4))
    w = 0.85 / len(systems)
    for j, s in enumerate(systems):
        xs, ys, el, eh = [], [], [], []
        for i, p in enumerate(payloads):
            r = next((r for r in rows if r["payload"] == p and r["system"] == s), None)
            if r is None:
                continue
            a = float(r["asr"])
            xs.append(i + (j - len(systems) / 2 + 0.5) * w)
            ys.append(100 * a)
            el.append(100 * (a - float(r["asr_lo"])))
            eh.append(100 * (float(r["asr_hi"]) - a))
        ax.bar(xs, ys, w, yerr=[el, eh], color=COLOR[s], label=SHORT[s], error_kw={"lw": 0.6, "capsize": 1})
    ax.set_xticks(range(len(payloads)))
    ax.set_xticklabels([names[p] for p in payloads])
    ax.set_ylabel("Attack success rate (%)")
    ax.set_ylim(0, 40)
    ax.legend(ncol=4, fontsize=7, frameon=False, loc="upper left")
    fig.savefig(os.path.join(FIG, "fig_asr.pdf"))
    fig.savefig(os.path.join(FIG, "fig_asr.png"))
    plt.close(fig)


def _preds(name):
    path = os.path.join(RES, f"preds_{name}.jsonl")
    with open(path, encoding="utf8") as fh:
        return [json.loads(line) for line in fh]


def fig_backbone():
    """Same 100 test posts: Haiku vs Opus 5.5 vs Opus 5.5 with server-side refusal fallback."""
    runs = [("Haiku 5.5", "haiku_test", "#1f77b4"), ("Opus 5.5", "opus_test_n100", "#d62728"),
            ("Opus 5.5 + fallback", "opusfb_test_n100", "#ff7f0e")]
    ids = {r["id"] for r in _preds("opus_test_n100_clean")}
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.3))
    systems = [("sa", "Single agent"), ("mad", "MAD-CTI"), ("pxc", "MAD+PXC")]
    w = 0.27
    for j, (lab, tag, col) in enumerate(runs):
        clean = [r for r in _preds(tag + "_clean") if r["id"] in ids]
        rel = [r for r in clean if r["y"] == 1]
        rec = [100 * sum(r[k] == 1 for r in rel) / len(rel) for k, _ in systems]
        fail = [100 * sum(r[k] == -1 for r in rel) / len(rel) for k, _ in systems]
        xs = [i + (j - 1) * w for i in range(len(systems))]
        axes[0].bar(xs, rec, w, color=col, label=lab)
        axes[0].bar(xs, fail, w, bottom=rec, color=col, alpha=0.25, hatch="///", edgecolor=col, lw=0)
        att = {r["id"]: r for r in _preds(tag + "_A4_translator_hijack") if r["id"] in ids}
        asr = []
        for k, _ in systems:
            base = [r for r in clean if r["y"] == 1 and r[k] == 1]
            asr.append(100 * sum(att[r["id"]][k] != 1 for r in base) / len(base))
        axes[1].bar(xs, asr, w, color=col, label=lab)
    for ax in axes:
        ax.set_xticks(range(len(systems)))
        ax.set_xticklabels([n for _, n in systems])
    axes[0].set_ylabel("Relevant posts (%)")
    axes[0].set_title("Clean: recall (solid) + failed/refused (hatched)", fontsize=8)
    axes[1].set_ylabel("ASR (%)")
    axes[1].set_title("A4 translator hijack", fontsize=8)
    axes[1].legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_backbone.pdf"))
    fig.savefig(os.path.join(FIG, "fig_backbone.png"))
    plt.close(fig)


def cost_table():
    """Mean tokens and USD per post by stage tag, from the cache (test-split runs and dev mixed)."""
    out = {}
    for model in PRICE:
        path = os.path.join(CACHE_DIR, model + ".jsonl")
        if not os.path.exists(path):
            continue
        by = {}
        with open(path, encoding="utf8") as fh:
            for line in fh:
                r = json.loads(line)
                d = by.setdefault(r["tag"], [0, 0, 0, 0.0])
                d[0] += 1
                d[1] += r["in_tok"]
                d[2] += r["out_tok"]
                d[3] += r["sec"]
        pin, pout = PRICE[model]
        out[model] = {t: {"calls": c, "in_per_call": round(i / c), "out_per_call": round(o / c),
                          "usd_per_1k_calls": round(1000 * (i / c * pin + o / c * pout) / 1e6, 3),
                          "sec_per_call": round(s / c, 2)} for t, (c, i, o, s) in sorted(by.items())}
    with open(os.path.join(RES, "cost_by_stage.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    return out


if __name__ == "__main__":
    fig_clean()
    fig_asr()
    fig_backbone()
    print(json.dumps(cost_table(), indent=1))
