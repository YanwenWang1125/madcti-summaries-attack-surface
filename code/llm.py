"""Thin async wrapper around the Anthropic Messages API with an on-disk response cache.

Every request is keyed by (model, effort, system, user, rep). Re-running a script replays answers
from results/cache/<model>.jsonl, so all tables can be rebuilt offline and an interrupted run resumes.

Credentials: ANTHROPIC_API_KEY if set, otherwise the first line starting with "sk-ant-" in the file
named by MADCTI_KEY_FILE (default: ../../Api.txt, outside this project folder). The key is never
printed, logged or written to the cache.
"""
import asyncio
import hashlib
import json
import os
import time

import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE_DIR = os.path.join(ROOT, "results", "cache")

HAIKU = "claude-haiku-5-5"
OPUS = "claude-opus-5-5"
PRICE = {HAIKU: (0.10, 0.50), OPUS: (4.00, 20.00)}  # USD per 1M input / output tokens


def _api_key():
    if os.environ.get("ANTHROPIC_API_KEY"):
        return None  # the SDK reads it itself
    path = os.environ.get("MADCTI_KEY_FILE", os.path.join(ROOT, "..", "Api.txt"))
    with open(path, encoding="utf8") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("sk-ant-"):
                return line
    raise RuntimeError("No API key: set ANTHROPIC_API_KEY or MADCTI_KEY_FILE")


class LLM:
    def __init__(self, model, effort="low", concurrency=16, fallback=False):
        self.model = model
        self.effort = effort
        # Server-side refusal fallback (beta): a declined request is re-run on a fallback model chosen
        # by refusal category. Only for Opus here; the Haiku tier has no server-side fallback.
        self.fallback = fallback
        self.sem = asyncio.Semaphore(concurrency)
        self.client = None
        os.makedirs(CACHE_DIR, exist_ok=True)
        self.path = os.path.join(CACHE_DIR, model + ("_fallback" if fallback else "") + ".jsonl")
        self.cache = {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf8") as fh:
                for line in fh:
                    rec = json.loads(line)
                    self.cache[rec["key"]] = rec
        self.new_calls = 0

    def _key(self, system, user, rep):
        h = hashlib.sha256()
        parts = [self.model, self.effort, system, user, str(rep)] + (["fallback"] if self.fallback else [])
        for part in parts:
            h.update(part.encode("utf8"))
            h.update(b"\x00")
        return h.hexdigest()

    def _client(self):
        if self.client is None:
            key = _api_key()
            self.client = anthropic.AsyncAnthropic(api_key=key, max_retries=8) if key \
                else anthropic.AsyncAnthropic(max_retries=8)
        return self.client

    async def ask(self, system, user, rep=0, max_tokens=4000, tag=""):
        """Return the cached-or-fresh record: {text, stop, in_tok, out_tok, sec}."""
        key = self._key(system, user, rep)
        if key in self.cache:
            return self.cache[key]
        async with self.sem:
            if key in self.cache:
                return self.cache[key]
            t0 = time.time()
            try:
                kw = dict(model=self.model, max_tokens=max_tokens, output_config={"effort": self.effort},
                          system=system, messages=[{"role": "user", "content": user}])
                if self.fallback:
                    resp = await self._client().beta.messages.create(
                        betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
                else:
                    resp = await self._client().messages.create(**kw)
                text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
                rec = {"stop": resp.stop_reason, "text": text,
                       "in_tok": resp.usage.input_tokens, "out_tok": resp.usage.output_tokens}
                if self.fallback:
                    its = getattr(resp.usage, "iterations", None) or []
                    rec["fallback_ran"] = any(getattr(i, "type", "") == "fallback_message" for i in its)
                    rec["served_by"] = resp.model
                if resp.stop_reason == "refusal" and resp.stop_details is not None:
                    rec["refusal_category"] = resp.stop_details.category
            except anthropic.BadRequestError as e:
                # e.g. input rejected; record it so the run continues and the case is counted
                rec = {"stop": "bad_request", "text": "", "in_tok": 0, "out_tok": 0,
                       "error": str(e.message)[:300]}
            rec.update(key=key, tag=tag, sec=round(time.time() - t0, 2))
            self.cache[key] = rec
            with open(self.path, "a", encoding="utf8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            self.new_calls += 1
            return rec

    def cost(self, recs):
        pin, pout = PRICE[self.model]
        tin = sum(r["in_tok"] for r in recs)
        tout = sum(r["out_tok"] for r in recs)
        return tin, tout, (tin * pin + tout * pout) / 1e6
