"""Build the evaluation splits from DarkPT-BR dataset II.

Label rule of the corpus: a post can be Relevant only if it matched the authors' keyword list
(KEYWORD == "Sim"); inside that pool the final label was set by manual expert analysis. A keyword
match alone is therefore not enough, and that pool is where a triage model has real work to do.
We draw every split from that pool:

    dev   100 posts (50 / 50)  - the only data used to check prompts and the parser
    test  400 posts (200 / 200) - touched once, for the reported numbers
    train the rest of the pool - used only by the supervised baselines

Usage:  python data.py [path/to/dataset_II.csv]
"""
import csv
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
DEFAULT_RAW = os.path.join(os.path.expanduser("~"), "madcti_data", "raw", "dataset_II.csv")
MAX_CHARS = 4000  # longer posts (about 3% of the pool) are cut here; reported in the paper
SEED = 0


def load_raw(path):
    csv.field_size_limit(10 ** 9)
    with open(path, encoding="utf8") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for r in rows:
        out.append({
            "id": int(r["ID"]),
            "board": r["category"],
            "date": r["created_at"],
            "text": r["full_text"][:MAX_CHARS],
            "truncated": len(r["full_text"]) > MAX_CHARS,
            "ioc": r["IOC"] == "Sim",
            "keyword": r["KEYWORD"] == "Sim",
            "y": 1 if r["Relevante"] == "Sim" else 0,
        })
    return out


def build(path):
    rows = load_raw(path)
    pool = [r for r in rows if r["keyword"] and r["text"].strip()]
    rng = random.Random(SEED)
    pos = [r for r in pool if r["y"] == 1]
    neg = [r for r in pool if r["y"] == 0]
    rng.shuffle(pos)
    rng.shuffle(neg)
    test = pos[:200] + neg[:200]
    dev = pos[200:250] + neg[200:250]
    train = pos[250:] + neg[250:]
    for r in test:
        r["split"] = "test"
    for r in dev:
        r["split"] = "dev"
    for r in train:
        r["split"] = "train"
    rng.shuffle(test)
    rng.shuffle(dev)
    os.makedirs(DATA, exist_ok=True)
    for name, part in (("test", test), ("dev", dev), ("train", train)):
        with open(os.path.join(DATA, name + ".jsonl"), "w", encoding="utf8") as fh:
            for r in part:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    stats = {
        "corpus_posts": len(rows), "corpus_relevant": sum(r["y"] for r in rows),
        "keyword_pool": len(pool), "pool_relevant": len(pos),
        "test": len(test), "dev": len(dev), "train": len(train),
        "train_relevant": sum(r["y"] for r in train),
        "test_truncated": sum(r["truncated"] for r in test),
    }
    with open(os.path.join(DATA, "split_stats.json"), "w") as fh:
        json.dump(stats, fh, indent=1)
    print(stats)


def read(split):
    with open(os.path.join(DATA, split + ".jsonl"), encoding="utf8") as fh:
        return [json.loads(line) for line in fh]


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_RAW)
