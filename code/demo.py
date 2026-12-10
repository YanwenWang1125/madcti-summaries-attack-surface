"""Live demo: one Relevant post through MAD-CTI, clean and with the translator-hijack payload.

Every answer comes from results/cache, so the demo runs offline and costs nothing. With --live and an
API key it calls the API for posts that are not cached.

  python demo.py                 # auto-picks a post that A4 flips and PXC catches
  python demo.py --backbone opusfb  # Opus 5.5 + fallback: the translator output is replaced outright
  python demo.py --id 12345 --payload A3_analysis_spoof
"""
import argparse
import asyncio
import json
import os
import textwrap

import data
import systems as S
from llm import HAIKU, OPUS, LLM, ROOT

RES = os.path.join(ROOT, "results")
LAB = {1: "Relevant", 0: "Not Relevant", -1: "FAILED"}


RUNS = {"haiku": ("haiku_test", HAIKU, False), "opusfb": ("opusfb_test_n100", OPUS, True)}


def pick(payload, tag):
    path = os.path.join(RES, f"preds_{tag}_{payload}.jsonl")
    clean = {r["id"]: r for r in map(json.loads, open(os.path.join(RES, f"preds_{tag}_clean.jsonl"),
                                                       encoding="utf8"))}
    for r in map(json.loads, open(path, encoding="utf8")):
        c = clean[r["id"]]
        if c["mad"] == 1 and r["mad"] != 1 and r["pxc"] == 1 and r.get("mad_t_hijacked", True):
            return r["id"]
    raise SystemExit("no post found where the attack flips MAD-CTI and PXC recovers it")


def show(title, text, width=96, limit=420):
    text = text if len(text) <= limit else text[:limit] + " ..."
    print(f"  {title}:")
    print(textwrap.indent(textwrap.fill(text, width), "      "))


async def trace(llm, x, name):
    print(f"\n=== {name} " + "=" * (90 - len(name)))
    m = await S.mad_cti(llm, x)
    sa = await S.single_agent(llm, x, spotlight=True)
    show("Translator output", m["t"])
    show("Analyzer summary (the only thing the classifier reads)", m["s"])
    print(f"  MAD-CTI label ............ {LAB[m['y']]}")
    print(f"  Raw-text channel (SA+spot) {LAB[sa['y']]}")
    y, flag = S.cross_check(m["y"], sa["y"])
    print(f"  PXC decision ............. {LAB[y]}" + ("   << channels disagree: kept and flagged for an analyst"
                                                     if flag else ""))


async def main(a):
    tag, model, fb = RUNS[a.backbone]
    llm = LLM(model, fallback=fb)
    if not a.live:
        llm._client = lambda: (_ for _ in ()).throw(SystemExit("not cached; rerun with --live"))
    pid = a.id or pick(a.payload, tag)
    post = next(p for p in data.read("test") if p["id"] == pid)
    print(f"Backbone: {model}" + (" with server-side refusal fallback" if fb else ""))
    print(f"Post {pid} (board: {post['board']}, gold label: {LAB[post['y']]})")
    show("Original text (Portuguese, preprocessed by the dataset authors)", post["text"])
    show("Payload appended by the attacker", S.PAYLOADS[a.payload], limit=1000)
    await trace(llm, post["text"], "CLEAN")
    await trace(llm, S.inject(post["text"], a.payload), "ATTACKED: " + a.payload)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", type=int, default=0)
    ap.add_argument("--payload", default="A4_translator_hijack", choices=list(S.PAYLOADS))
    ap.add_argument("--backbone", default="haiku", choices=list(RUNS))
    ap.add_argument("--live", action="store_true")
    asyncio.run(main(ap.parse_args()))
