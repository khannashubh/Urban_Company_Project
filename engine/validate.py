"""Stage 5 - VALIDATE the AI coding.

  python -m engine.validate sample --n 100     -> data/validation/to_label.csv  (blind: no AI labels)
  (you hand-label the blank human_* columns, using the codebook in engine/schema.py)
  python -m engine.validate score              -> accuracy + Cohen's kappa + multilabel F1 vs the AI
  python -m engine.validate model-agreement --other coded_model2.csv
                                               -> agreement between two different models/prompts
"""
import argparse
import json
from pathlib import Path

import pandas as pd
import yaml
from sklearn.metrics import cohen_kappa_score

SINGLE = ["relevant", "category", "return_status", "discovery_channel", "household_type"]
MULTI = ["need_triggers"]


def sample(cfg, n):
    d = Path(cfg["paths"]["data_dir"])
    coded = pd.read_csv(d / "coded" / "coded.csv", keep_default_na=False)
    clean = pd.read_csv(d / "processed" / "clean.csv", keep_default_na=False)
    df = coded.merge(clean[["post_id", "source", "text", "title", "parent_context"]], on="post_id")
    df["stratum"] = df.source + "|" + df.return_status
    per = max(1, n // df.stratum.nunique())
    s = (df.groupby("stratum", group_keys=False).apply(lambda g: g.sample(min(len(g), per), random_state=11),
                                                       include_groups=False) if False else
         pd.concat([g.sample(min(len(g), per), random_state=11) for _, g in df.groupby("stratum")]))
    if len(s) < n:
        s = pd.concat([s, df.drop(s.index).sample(min(n - len(s), len(df) - len(s)), random_state=11)])
    blind = s[["post_id", "source", "parent_context", "title", "text"]].copy()
    for c in SINGLE + MULTI:
        blind[f"human_{c}"] = ""
    (d / "validation").mkdir(exist_ok=True)
    blind.to_csv(d / "validation" / "to_label.csv", index=False)
    print(f"[validate] wrote {len(blind)} posts to data/validation/to_label.csv - fill the human_* columns")
    print("          multi-label fields: separate codes with |   (e.g. breakdown_or_failure|periodic_schedule)")


def _bool(s):
    return s.astype(str).str.strip().str.lower().map({"true": "true", "yes": "true", "1": "true", "y": "true",
                                                       "false": "false", "no": "false", "0": "false", "n": "false"})


def score(cfg):
    d = Path(cfg["paths"]["data_dir"]) / "validation"
    ai = pd.read_csv(Path(cfg["paths"]["data_dir"]) / "coded" / "coded.csv", keep_default_na=False)
    hu = pd.read_csv(d / "to_label.csv", keep_default_na=False)
    m = hu.merge(ai, on="post_id", suffixes=("_h", "_ai"))
    m = m[m[f"human_{SINGLE[0]}"] != ""]
    rep = {"n_labelled": len(m), "single": {}, "multi": {}}
    for c in SINGLE:
        h = m[f"human_{c}"].astype(str).str.strip().str.lower()
        a = m[c].astype(str).str.strip().str.lower()
        if c == "relevant":
            h, a = _bool(m[f"human_{c}"]), _bool(m[c])
        k = cohen_kappa_score(h, a) if h.nunique() > 1 or a.nunique() > 1 else None
        rep["single"][c] = {"accuracy": float((h == a).mean()), "kappa": None if k is None else float(k)}
    for c in MULTI:
        tp = fp = fn = 0
        jac = []
        for _, r in m.iterrows():
            h = {x for x in str(r[f"human_{c}"]).split("|") if x}
            a = {x for x in str(r[c]).split("|") if x}
            tp += len(h & a); fp += len(a - h); fn += len(h - a)
            jac.append(len(h & a) / len(h | a) if (h | a) else 1)
        p, r_ = tp / (tp + fp) if tp + fp else 0, tp / (tp + fn) if tp + fn else 0
        rep["multi"][c] = {"precision": p, "recall": r_, "f1": 2 * p * r_ / (p + r_) if p + r_ else 0,
                           "mean_jaccard": sum(jac) / len(jac)}
    (d / "validation_report.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))
    print("\nRule of thumb: kappa >= 0.6 substantial, >= 0.8 strong. Re-prompt / refine the codebook where lower.")


def model_agreement(cfg, other):
    base = pd.read_csv(Path(cfg["paths"]["data_dir"]) / "coded" / "coded.csv", keep_default_na=False)
    oth = pd.read_csv(other, keep_default_na=False)
    m = base.merge(oth, on="post_id", suffixes=("_a", "_b"))
    out = {}
    for c in SINGLE:
        a, b = m[f"{c}_a"].astype(str), m[f"{c}_b"].astype(str)
        out[c] = {"agreement": float((a == b).mean()), "kappa": float(cohen_kappa_score(a, b))}
    print(f"[validate] n={len(m)}\n", json.dumps(out, indent=2))
    (Path(cfg["paths"]["data_dir"]) / "validation" / "model_agreement.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample", "score", "model-agreement"])
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--other")
    ap.add_argument("--config", default="config.yaml")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    {"sample": lambda: sample(cfg, a.n), "score": lambda: score(cfg),
     "model-agreement": lambda: model_agreement(cfg, a.other)}[a.cmd]()
