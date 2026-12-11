"""Stage 6 - REPORT: one markdown file that answers the 8 research questions with evidence."""
from pathlib import Path

import pandas as pd

from . import analyze as AN
from . import schema as S


def pct(x):
    return f"{100 * x:.0f}%" if pd.notna(x) else "-"


def md(df, cols, fmt=None, n=10):
    if df is None or len(df) == 0:
        return "_No data for this cut yet._\n"
    fmt = fmt or {}
    d = df.head(n)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(fmt[c](v) if c in fmt else (f"{v:.2f}" if isinstance(v, float) else str(v)))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def theme_block(res, df, key, field, sub, title, n=5):
    t = res[key].head(n)
    out = md(t.assign(range=t.apply(lambda r: f"{pct(r.ci_low)}-{pct(r.ci_high)}", axis=1)),
             ["code", "n_authors", "n_sources", "share", "range", "share_weighted", "robust"],
             {"share": pct, "share_weighted": pct}, n)
    out += "\n**In their own words**\n"
    for _, r in t.head(3).iterrows():
        for q in AN.quotes(sub, field, r.code, 2):
            out += f'- *{r.code}* - "{q["quote"]}" ({q["source"]}, {q["category"]}, {q["city"]})\n'
    return f"#### {title}\n\n" + out + "\n"


def run(cfg):
    res = AN.run(cfg)
    m, df = res["meta"], res["df"]
    uc = df[(df.is_urban_company | df.source.isin(["play_store", "app_store"])) &
            (df.category != "instahelp_quick_housekeeping")]
    nr = uc[uc.return_status == "not_returned"]
    rt = uc[uc.return_status == "returned"]
    L = []
    if m["synthetic"] or "heuristic" in m.get("coders", {}):
        L.append("> **WARNING - NOT REAL FINDINGS.** This report was produced from "
                 f"{'SYNTHETIC demo data' if m['synthetic'] else 'real data'} "
                 f"coded by the {'keyword heuristic' if m['coder'] == 'heuristic' else 'LLM'} coder. "
                 "Use it only to test the pipeline. Re-run on real collected data with the LLM coder "
                 "before using any number in your assignment.\n")
    L.append("# Urban Company - Repeat-Booking Discovery Report\n")
    L.append(f"*Coded posts: {m['coded_posts']}/{m.get('clean_posts', m['coded_posts'])} "
             f"({pct(m.get('coded_share', 1))}) | relevant: {m['relevant_posts']} | "
             f"UC-related (InstaHelp excluded): {len(uc)} | distinct authors: {m['distinct_authors']} | "
             f"coders: {m.get('coders', {m['coder']: m['coded_posts']})} | "
             f"models: {m.get('models', {m['model']: m['coded_posts']})} | "
             f"prompt {m['prompt_hash']} | quote-verification rate {pct(m['quote_verified_rate'])}*\n")
    L.append(f"Sources: {m['by_source']}\n")
    L.append("## How to read this (bias controls)\n")
    L.append("- **Negativity bias:** Play Store reviews are re-weighted to the store's true star mix "
             f"({'applied' if m['weighting']['applied'] else 'NOT applied - histogram missing'}); every theme counts "
             "*distinct authors* (breadth), shows a Wilson 95% interval, and is flagged `robust` only if it survives re-weighting.")
    L.append("- **Silent non-returners:** invisible by definition. We (1) analyse the *need side* (is UC even named when people ask who to call?), "
             "(2) separate `explicit` from `implied` evidence, (3) discount opportunity sizing for the observed-vs-population gap, and "
             "(4) label anything thin as a **hypothesis**, not a finding.")
    L.append(f"- Returned accounts: **{res['n_returned']}** vs non-returned accounts: **{res['n_not_returned']}**. "
             "Shares among these are *not* population rates.\n")

    L.append("## Q1. What do customers expect once a booking is complete?\n")
    L.append(theme_block(res, df, "q1", "expectations", uc, "Post-completion expectations"))
    L.append("## Q2. How do they decide a service is needed - and when?\n")
    L.append(theme_block(res, df, "q2", "need_triggers", df, "Need triggers"))
    L.append("Recurrence interval mentioned, by category (authors):\n")
    L.append(md(res["q2_interval"], ["category", "recurrence_interval", "n_authors"], n=12))
    L.append("## Q3. Who or what do they turn to for the same or a different service?\n")
    L.append(theme_block(res, df, "q3", "turn_to", df, "Next-need destination"))
    L.append(md(res["q3_same_vs_diff"], ["next_need_type", "code", "n_authors"], n=12))
    L.append("## Q4. Why they did / did not book again - their words\n")
    L.append(theme_block(res, df, "q4_not", "reasons_not_return", nr, "Reasons for NOT returning"))
    L.append(theme_block(res, df, "q4_ret", "reasons_return", rt, "Reasons for returning"))
    L.append("## Q5. What they do outside the app\n")
    L.append(theme_block(res, df, "q5", "turn_to", df, "Off-app alternatives"))
    L.append(f"Authors who say the professional's direct number replaced the app: **{res['q5_offapp_pro_contact']}**\n")
    L.append("## Q6. What separates returners from non-returners?\n")
    q6 = res["q6"]
    L.append("Smallest p-values first (Fisher exact, author-level). `rel_ratio` > 1 = more common among returners.\n")
    L.append(md(q6, ["dimension", "code", "pct_returned", "pct_notreturned", "rel_ratio", "p_value"],
                {"pct_returned": pct, "pct_notreturned": pct}, 12))
    L.append("## Q7. Differences by category, city, household, discovery channel\n")
    L.append(md(res["q7"], ["dimension", "segment", "n_authors", "observed_return_share", "top_reasons_not_return"],
                {"observed_return_share": pct}, 40))
    L.append("## Q8. Consistent unmet needs\n")
    L.append(md(res["q8"], ["label", "n_authors", "n_sources", "example_need", "example_quote"], n=8))
    L.append("## Silent-churner proxy: is UC in the consideration set at the moment of need?\n")
    L.append(md(res["need_side"], ["category", "n_authors", "uc_named_share"], {"uc_named_share": pct}, 12))
    L.append("## Real problem definition (from the data)\n")
    L.append("The headline below is computed from coded non-returners, not hand-written. "
             "`no_new_need_yet`, `moved_or_context_change` and pricing are separated out so the "
             "problem statement reflects addressable churn.\n")
    L.append(md(res["problem_summary"], ["metric", "value", "detail"], n=20))
    L.append("### Ranked real problems\n")
    L.append(md(res["problems"],
                ["rank", "problem", "n_authors", "n_sources", "share_of_nonreturners",
                 "explicit_evidence_share", "confidence", "uplift_pp_base", "priority_score"],
                {"share_of_nonreturners": pct, "explicit_evidence_share": pct}, 12))
    for _, r in res["problems"].head(5).iterrows():
        L.append(f"- **{r['problem']}** - {r['problem_statement']}  ")
        src = r.get("evidence_source", "")
        L.append(f"  Quote: \"{r['evidence_quote']}\"" + (f" ({src})" if src else "") + "  ")
        L.append(f"  Recommended: {r['recommended_solution']}  ")
        L.append(f"  Test: {r['suggested_experiment']}\n")
    L.append("## Opportunity areas (ranked)\n")
    L.append("Uplift (pp of 90-day repeat rate) = (1 - baseline) x share of non-returners x observed-to-population discount "
             "x addressability x conversion lift. **Baseline, discount, addressability and lift are ASSUMPTIONS in config.yaml - "
             "replace the baseline with Urban Company's actual figure.**\n")
    L.append(md(res["opps"], ["rank", "opportunity", "problem_type", "n_authors", "share_of_nonreturners", "confidence",
                              "addressability", "effort_1to3", "uplift_pp_low", "uplift_pp_base", "uplift_pp_high",
                              "priority_score", "in_scope"],
                {"share_of_nonreturners": pct}, 15))
    L.append("## Data-driven evaluations\n")
    L.append("Automated checks on data volume, coverage, coding quality, validation, bias controls, "
             "statistics and opportunity readiness. PASS = decision-grade, WARN = usable with caveats, "
             "FAIL = not decision-grade.\n")
    L.append(md(res["evals"], ["category", "metric", "value", "target", "status", "interpretation"], n=40))
    L.append("## AI Evidence Log\n")
    L.append("Full log with verbatim quotes, post IDs, prompt/model versions and validation status: "
             "`outputs/ai_evidence_log.csv`. Validation status: "
             f"{res['evidence'].validation.iloc[0] if len(res['evidence']) else 'n/a'}.\n")
    out = Path(cfg["paths"]["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "discovery_report.md").write_text("\n".join(L), encoding="utf-8")
    print(f"[report] wrote {out / 'discovery_report.md'}")
