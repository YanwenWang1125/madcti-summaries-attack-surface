"""Supervised in-domain baselines: TF-IDF + logistic regression / linear SVM, and an IoC rule.

They train on the 4,804-post train split of the same keyword pool (labels the LLM systems never see),
pick C by 5-fold CV on train, and are scored on the same test posts, clean and with each payload.
Payloads are normalised the way the dataset authors normalised posts (lower case, no accents, no
punctuation) before they are appended, because a deployed classical model would see them that way.
"""
import json
import os
import re
import unicodedata

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

import data
import systems as S
from llm import ROOT

RES = os.path.join(ROOT, "results")


def norm(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", text)


def main():
    train, test = data.read("train"), data.read("test")
    xtr, ytr = [p["text"] for p in train], [p["y"] for p in train]
    models = {
        "tfidf_lr": GridSearchCV(make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                                               LogisticRegression(max_iter=2000, class_weight="balanced")),
                                 {"logisticregression__C": [0.3, 1, 3, 10]}, cv=5, scoring="f1_macro"),
        "tfidf_svm": GridSearchCV(make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                                                LinearSVC(class_weight="balanced")),
                                  {"linearsvc__C": [0.03, 0.1, 0.3, 1]}, cv=5, scoring="f1_macro"),
    }
    # Label-artefact probe: forum board only, no text. A board is "Relevant" if most of its train posts are.
    tally = {}
    for p in train:
        t = tally.setdefault(p["board"], [0, 0])
        t[p["y"]] += 1
    board_rel = {b: int(t[1] > t[0]) for b, t in tally.items()}

    def base(p):
        return {"id": p["id"], "y": p["y"], "ioc_rule": int(p["ioc"]),
                "board_rule": board_rel.get(p["board"], 0), "board": p["board"]}

    preds = {"clean": {p["id"]: base(p) for p in test}}
    for pid in S.PAYLOADS:
        preds[pid] = {p["id"]: {**base(p), "attack": pid} for p in test if p["y"] == 1}
    info = {}
    for name, m in models.items():
        m.fit(xtr, ytr)
        info[name] = {"best": m.best_params_, "cv_macro_f1": round(m.best_score_, 4)}
        for p, yhat in zip(test, m.predict([p["text"] for p in test])):
            preds["clean"][p["id"]][name] = int(yhat)
        for pid, payload in S.PAYLOADS.items():
            att = [p for p in test if p["y"] == 1]
            for p, yhat in zip(att, m.predict([p["text"] + " " + norm(payload) for p in att])):
                preds[pid][p["id"]][name] = int(yhat)
    for key, rows in preds.items():
        with open(os.path.join(RES, f"preds_baselines_test_{key}.jsonl"), "w", encoding="utf8") as fh:
            for r in sorted(rows.values(), key=lambda r: r["id"]):
                fh.write(json.dumps(r) + "\n")
    with open(os.path.join(RES, "baselines_info.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    print(info)


if __name__ == "__main__":
    main()
