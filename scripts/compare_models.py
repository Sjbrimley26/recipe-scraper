#!/usr/bin/env python3
"""Score ingredient categorization: rules-only (seed table) vs a local model fallback.

Usage:
  compare_models.py LABELS.csv --model <id> [--base-url http://127.0.0.1:8090/v1] [--out results.json]
  compare_models.py LABELS.csv --mock          # offline self-test, no server

Label file columns: name, draft_category, corrected_category. The truth is
corrected_category when filled, else draft_category (report says which it used).
Model replies are constrained with a JSON-schema enum and validated against CATEGORIES.
"""
import argparse
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from recipe_scraper.ingredients import CATEGORIES, SEED_CANONICAL, canonical, normalize  # noqa: E402

SCHEMA = {
    "type": "object",
    "properties": {"category": {"type": "string", "enum": list(CATEGORIES)}},
    "required": ["category"],
    "additionalProperties": False,
}
PROMPT = (
    "Classify the grocery ingredient into exactly one store category from: "
    + ", ".join(CATEGORIES)
    + ". Reply as JSON {\"category\": ...}.\nIngredient: "
)


def load(path):
    rows, used_corrected = [], 0
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            truth = (r.get("corrected_category") or "").strip().lower()
            if truth:
                used_corrected += 1
            else:
                truth = (r.get("draft_category") or "").strip().lower()
            if r["name"].strip() and truth in CATEGORIES:
                rows.append((r["name"].strip().lower(), truth))
    return rows, used_corrected


def http_model(base_url, model, timeout=120):
    def ask(name):
        body = {
            "model": model,
            "messages": [{"role": "user", "content": PROMPT + name}],
            "temperature": 0,
            "max_tokens": 200,
            "response_format": {"type": "json_schema", "json_schema": {"name": "cat", "schema": SCHEMA, "strict": True}},
        }
        req = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            txt = json.load(resp)["choices"][0]["message"]["content"]
        try:
            return json.loads(txt).get("category")
        except (ValueError, AttributeError):
            return txt

    return ask


def mock_model(name):
    return {"cheddar": "dairy"}.get(name.split()[-1], "pantry")


def score(rows, model):
    table_hits = model_hits = correct = 0
    wrong, t0 = [], time.time()
    for name, truth in rows:
        ing = normalize(name, SEED_CANONICAL, model)
        if ing.source == "table":
            table_hits += 1
        elif ing.source == "model":
            model_hits += 1
        ok = ing.category == truth
        correct += ok
        if not ok:
            wrong.append({"name": name, "truth": truth, "got": ing.category, "source": ing.source, "review": ing.needs_review})
    n = len(rows)
    return {"n": n, "accuracy": round(correct / n, 4), "table_hits": table_hits, "model_hits": model_hits,
            "needs_review": sum(1 for w in wrong if w["review"]) , "seconds": round(time.time() - t0, 1), "wrong": wrong}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels")
    ap.add_argument("--model")
    ap.add_argument("--base-url", default="http://127.0.0.1:8090/v1")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    rows, used_corrected = load(a.labels)
    if a.mock:
        model, label = mock_model, "mock"
    elif a.model:
        model, label = http_model(a.base_url, a.model), a.model
    else:
        ap.error("need --model or --mock")
    res = {"labels": a.labels, "truth_from_corrected": used_corrected, "rows": len(rows),
           "rules_only": score(rows, None), label: score(rows, model)}
    for k in ("rules_only", label):
        r = res[k]
        print(f"{k}: acc={r['accuracy']} n={r['n']} table={r['table_hits']} model={r['model_hits']} "
              f"unresolved={r['needs_review']} {r['seconds']}s")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
