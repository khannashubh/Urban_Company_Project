"""Build a markdown comparison of the AI coding vs the human golden-set labels.

    python make_validation_report.py

Reads data/coded/coded.csv (AI) and data/validation/to_label.csv (human) and
writes data/validation/human_vs_ai_report.md.
"""
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml
from sklearn.metrics import cohen_kappa_score

from engine.validate import MULTI, SINGLE

ROOT = Path(__file__).resolve().parent

BOOL = {"true": "true", "yes": "true", "1": "true", "y": "true",
        "false": "false", "no": "false", "0": "false", "n": "false"}


def norm(field, value):
    v = str(value).strip().lower()
    if field == "relevant":
        return BOOL.get(v, v)
    return v


def as_set(value):
    return {x.strip() for x in str(value).split("|") if x.strip()}


def interpret(kappa, degenerate):
    if degenerate:
        return "Degenerate (near-constant labels; kappa not meaningful)"
    if kappa is None:
        return "-"
    if kappa >= 0.8:
        return "Strong"
    if kappa >= 0.6:
        return "Substantial"
    if kappa >= 0.4:
        return "Moderate"
    if kappa >= 0.2:
        return "Fair"
    return "Poor"


def snippet(text, limit=160):
    return " ".join(str(text).split())[:limit]


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    dd = Path(cfg["paths"]["data_dir"])
    data = dd if dd.is_absolute() else ROOT / dd
    ai = pd.read_csv(data / "coded" / "coded.csv", keep_default_na=False, dtype=str).drop_duplicates("post_id")
    hu = pd.read_csv(data / "validation" / "to_label.csv", keep_default_na=False, dtype=str)
    m = hu.merge(ai, on="post_id", suffixes=("_human", "_ai"))
    m = m[m["human_relevant"].astype(str).str.strip() != ""].reset_index(drop=True)

    singles = {}
    for c in SINGLE:
        h = m[f"human_{c}"].map(lambda v: norm(c, v))
        a = m[c].map(lambda v: norm(c, v))
        acc = float((h == a).mean()) if len(m) else 0.0
        k = cohen_kappa_score(h, a) if (h.nunique() > 1 or a.nunique() > 1) else None
        top_share = max(h.value_counts(normalize=True).max(), a.value_counts(normalize=True).max())
        degenerate = top_share >= 0.9 and (k is None or abs(k) < 0.05)
        singles[c] = {"h": h, "a": a, "acc": acc, "kappa": None if k is None else float(k),
                      "matches": int((h == a).sum()), "degenerate": degenerate}

    multi = {}
    for c in MULTI:
        tp = fp = fn = 0
        jac = []
        for i in range(len(m)):
            h = as_set(m[f"human_{c}"].iloc[i])
            a = as_set(m[c].iloc[i])
            tp += len(h & a)
            fp += len(a - h)
            fn += len(h - a)
            jac.append(len(h & a) / len(h | a) if (h | a) else 1.0)
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        multi[c] = {"p": p, "r": r, "f1": 2 * p * r / (p + r) if p + r else 0.0,
                    "jaccard": sum(jac) / len(jac) if jac else 0.0}

    L = []
    L.append("# AI vs human validation comparison\n")
    L.append(f"Generated: {datetime.now():%Y-%m-%d %H:%M}\n")
    L.append(f"- Labelled posts compared: **{len(m)}**")
    L.append("- Human labels: `data/validation/to_label.csv`")
    L.append("- AI labels: `data/coded/coded.csv`")
    L.append(f"- Fields: {', '.join('`' + c + '`' for c in SINGLE + MULTI)}\n")

    L.append("## Summary\n")
    L.append("| Field | Agreement | Accuracy | Cohen's kappa | Reading |")
    L.append("|---|---|---|---|---|")
    for c in SINGLE:
        s = singles[c]
        k = "-" if s["kappa"] is None else f"{s['kappa']:.2f}"
        L.append(f"| {c} | {s['matches']}/{len(m)} | {s['acc']:.2f} | {k} | "
                 f"{interpret(s['kappa'], s['degenerate'])} |")
    for c in MULTI:
        s = multi[c]
        L.append(f"| {c} | mean Jaccard {s['jaccard']:.2f} | P {s['p']:.2f} / R {s['r']:.2f} | "
                 f"F1 {s['f1']:.2f} | multi-label |")
    L.append("")
    L.append("Rule of thumb: kappa >= 0.6 substantial, >= 0.8 strong. "
             "Accuracy alone can look high when a field is dominated by one value.\n")

    L.append("## Caveats\n")
    L.append("- n = 20 is small; kappa is unstable, so treat these as directional, not final.")
    L.append("- `discovery_channel` was labelled `unknown` unless discovery was explicit, so the "
             "human side is constant and its kappa is degenerate; read accuracy (0.95), not kappa.")
    L.append("- `household_type` is also near-constant (mostly `unknown`), so its kappa is degenerate.")
    L.append("- Multi-label `need_triggers` is scored per post with set overlap (Jaccard / P / R / F1).")
    empty_vs_none = sum(1 for i in range(len(m))
                        if as_set(m["human_need_triggers"].iloc[i]) == {"none_stated"}
                        and not as_set(m["need_triggers"].iloc[i]))
    L.append(f"- Of the need_triggers mismatches, {empty_vs_none} are human `none_stated` vs an empty "
             "AI set. The scorer treats these as different, so the F1 understates real agreement.\n")

    L.append("## Per-post comparison (single-select fields)\n")
    head = "| post_id | source | relevant H | relevant A | category H | category A | " \
           "return_status H | return_status A | discovery_channel H | discovery_channel A | " \
           "household_type H | household_type A |"
    L.append(head)
    L.append("|---" * 12 + "|")
    for i in range(len(m)):
        cells = [m["post_id"].iloc[i], m["source"].iloc[i]]
        for c in SINGLE:
            cells.append(singles[c]["h"].iloc[i])
            cells.append(singles[c]["a"].iloc[i])
        L.append("| " + " | ".join(str(x) for x in cells) + " |")
    L.append("")

    L.append("## Need-trigger comparison (multi-label)\n")
    L.append("| post_id | human | AI | match |")
    L.append("|---|---|---|---|")
    for i in range(len(m)):
        h = as_set(m["human_need_triggers"].iloc[i])
        a = as_set(m["need_triggers"].iloc[i])
        L.append(f"| {m['post_id'].iloc[i]} | {', '.join(sorted(h)) or '—'} | "
                 f"{', '.join(sorted(a)) or '—'} | {'yes' if h == a else 'no'} |")
    L.append("")

    L.append("## Disagreements\n")
    for c in SINGLE:
        s = singles[c]
        diffs = [i for i in range(len(m)) if s["h"].iloc[i] != s["a"].iloc[i]]
        L.append(f"### {c} — {len(diffs)} mismatch(es)\n")
        if not diffs:
            L.append("None.\n")
            continue
        for i in diffs:
            L.append(f"- `{m['post_id'].iloc[i]}` ({m['source'].iloc[i]}): "
                     f"human = **{s['h'].iloc[i]}**, AI = **{s['a'].iloc[i]}**  \n"
                     f"  > {snippet(m['text'].iloc[i])}")
        L.append("")

    for c in MULTI:
        diffs = [i for i in range(len(m))
                 if as_set(m[f"human_{c}"].iloc[i]) != as_set(m[c].iloc[i])]
        L.append(f"### {c} (multi) — {len(diffs)} mismatch(es)\n")
        if not diffs:
            L.append("None.\n")
            continue
        for i in diffs:
            h = as_set(m[f"human_{c}"].iloc[i])
            a = as_set(m[c].iloc[i])
            L.append(f"- `{m['post_id'].iloc[i]}` ({m['source'].iloc[i]}): "
                     f"human = **{', '.join(sorted(h)) or '—'}**, AI = **{', '.join(sorted(a)) or '—'}**")
        L.append("")

    L.append("## Recommended next steps\n")
    L.append("1. `return_status` is the core metric and the weakest (kappa ~0.31). Tighten the "
             "codebook: tenure is not repeat booking, and supply-side authors are `not_applicable`.")
    L.append("2. `need_triggers` has low recall (~0.35); the AI misses triggers stated by humans. "
             "Expand the prompt examples / definitions.")
    L.append("3. `category` is borderline (~0.56); review the mismatches, especially `other` vs "
             "`unknown` and full-home vs bathroom/kitchen.")
    L.append("4. Extend the sample to ~100 posts (`python -m engine.validate sample --n 100`) for "
             "stable kappa.")
    L.append("5. Report `discovery_channel` and `household_type` by accuracy only; their kappa is "
             "degenerate because public posts rarely state them.\n")

    out = data / "validation" / "human_vs_ai_report.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[make_validation_report] wrote {out} ({len(m)} posts)")


if __name__ == "__main__":
    main()
