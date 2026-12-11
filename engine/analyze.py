"""Stage 4 - QUANTIFY, de-bias, compare, size opportunities, and write the AI Evidence Log.

Bias handling built in:
 * negativity bias  -> Play Store rating re-weighting against the store's true star histogram;
                       breadth-based counting (1 author = 1 vote per theme); Wilson CIs;
                       'robust' flag = theme survives re-weighting.
 * silent churners  -> (a) need-side analysis of recommendation-seeking posts (is UC even named when
                       the need arises?), (b) 'implied' evidence tier, (c) opportunity sizing is
                       discounted by observed_to_population_discount, (d) confidence tiers:
                       only breadth + multi-source + explicit evidence earns 'High'.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

from . import schema as S

IGNORE = {"nothing", "none_stated", "unknown", ""}

# Reasons that are NOT product failures (no new need, moved away) or are out of scope (pricing).
NON_PROBLEM = {"no_new_need_yet", "moved_or_context_change", "other"}
OUT_OF_SCOPE = {"price_perceived_higher"}

PROBLEM_STATEMENTS = {
    "forgot_uc_or_no_prompt": "Nothing reminds customers when the next service is due, so UC is forgotten.",
    "unaware_other_categories": "Customers do not know UC offers the service they need next.",
    "wanted_same_pro_unavailable": "Customers want their trusted professional but cannot get them again.",
    "quality_or_redo_hassle": "Poor job quality and redo/warranty friction erode repeat trust.",
    "support_or_refund_experience": "A bad support or refund experience stops the next booking.",
    "local_provider_default": "A trusted local provider becomes the default at the next need.",
    "pro_direct_contact_offapp": "The professional's direct number moves repeat demand off the app.",
    "booking_friction_or_slots": "Booking friction (slots, cancellations, steps) blocks repeat booking.",
    "trust_or_safety_concern": "Safety, trust or privacy concerns block the next booking.",
    "app_ux_or_bug": "App bugs, login or payment problems block repeat booking.",
    "price_perceived_higher": "UC is perceived as costlier than local alternatives (out of scope as a lever).",
    "no_new_need_yet": "The customer simply had no new need in the window (not a failure).",
    "moved_or_context_change": "The customer moved city/home or their circumstances changed.",
}

PROBLEM_TYPES = {
    "no_new_need_yet": "not a churn problem",
    "moved_or_context_change": "not addressable",
    "price_perceived_higher": "out of scope (pricing)",
    "other": "unclassified",
}

SOLUTIONS = {
    "forgot_uc_or_no_prompt": "Lifecycle nudges keyed to each service's natural reorder window (AC before summer, deep clean every 3 months) plus a 'my next service' reminder.",
    "unaware_other_categories": "Cross-category discovery at the moment of need: 'people who booked X also need Y', post-service recommendations and service bundles.",
    "wanted_same_pro_unavailable": "Favourite-pro availability and priority rebooking of the same professional, with transparent alternates when unavailable.",
    "quality_or_redo_hassle": "Stronger quality checklists, one-tap no-friction redo/warranty, and post-job verification.",
    "support_or_refund_experience": "Faster in-app resolution, refund tracking and proactive follow-up on complaints.",
    "local_provider_default": "Earn the local switch by making verified pros, neighbourhood proof and guarantees visible.",
    "pro_direct_contact_offapp": "Keep the pro relationship inside the app: saved pros, direct rebook and in-app repeat incentives.",
    "booking_friction_or_slots": "Faster rebooking, saved addresses/slots, fewer steps and more reliable slot availability.",
    "trust_or_safety_concern": "Stronger safety and verification cues, pro profiles, guarantees and privacy controls.",
    "app_ux_or_bug": "Fix the top app bugs and friction in login, payments and the booking flow.",
}

EXPERIMENTS = {
    "forgot_uc_or_no_prompt": "A/B: seasonal reorder reminder vs control; measure 90-day repeat rate.",
    "unaware_other_categories": "A/B: cross-category recommendation module on the post-service screen.",
    "wanted_same_pro_unavailable": "A/B: favourite-pro priority rebooking vs normal assignment.",
    "quality_or_redo_hassle": "A/B: checklist + one-tap redo vs current warranty flow.",
    "support_or_refund_experience": "A/B: proactive complaint follow-up and refund tracking.",
    "local_provider_default": "A/B: trust proof (guarantee, verified pro) on repeat prompts.",
    "pro_direct_contact_offapp": "A/B: saved-pro direct rebook nudge vs generic rebook reminder.",
    "booking_friction_or_slots": "A/B: one-tap rebook with saved slot vs full booking flow.",
    "trust_or_safety_concern": "A/B: safety/verification proof in repeat prompts.",
    "app_ux_or_bug": "Instrument funnel; fix top drop-off bugs, then measure repeat.",
}


# ------------------------------------------------------------------ helpers
def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0, (c - m) / d), min(1, (c + m) / d)


def explode(df, field):
    r = df[df[field] != ""].copy()
    r["code"] = r[field].str.split("|")
    r = r.explode("code")
    return r[~r["code"].isin(IGNORE)]


def load(cfg):
    d = Path(cfg["paths"]["data_dir"])
    coded = pd.read_csv(d / "coded" / "coded.csv", keep_default_na=False)
    clean = pd.read_csv(d / "processed" / "clean.csv", keep_default_na=False)
    cols = ["post_id", "source", "source_detail", "author_hash", "date", "rating", "url", "is_synthetic", "text"]
    df = coded.merge(clean[cols], on="post_id", how="left")
    for b in S.BOOL_FIELDS + ["quote_verified"]:
        df[b] = df[b].astype(str).str.lower().eq("true")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    hist = None
    hp = d / "meta" / "rating_histogram.json"
    if hp.exists():
        hist = {int(k): v for k, v in json.loads(hp.read_text(encoding="utf-8")).items()}
    return df, hist


def add_weights(df, hist, cap=10.0):
    """Post-stratify Play Store reviews to the store's real star distribution."""
    df = df.copy()
    df["w"] = 1.0
    info = {"applied": False}
    m = (df.source == "play_store") & df.rating.notna()
    if hist and m.sum() >= 50:
        pop = pd.Series(hist, dtype=float)
        pop = pop / pop.sum()
        samp = df[m].rating.value_counts(normalize=True)
        w = {s: min(cap, pop.get(s, 0) / samp[s]) for s in samp.index if samp[s] > 0}
        df.loc[m, "w"] = df.loc[m, "rating"].map(w)
        info = {"applied": True, "weights": {int(k): round(v, 3) for k, v in w.items()},
                "population_share": {int(k): round(v, 3) for k, v in pop.items()},
                "sample_share": {int(k): round(v, 3) for k, v in samp.items()}}
    return df, info


def prevalence(df, field, defs):
    cols = ["code", "definition", "n_posts", "n_authors", "n_sources", "share", "ci_low", "ci_high",
            "share_weighted", "robust"]
    base = df.drop_duplicates("author_hash")
    N, W = len(base), base.w.sum()
    ex = explode(df, field)
    rows = []
    for code, g in ex.groupby("code"):
        a = g.sort_values("w", ascending=False).drop_duplicates("author_hash")
        lo, hi = wilson(len(a), N)
        sw = a.w.sum() / W if W else 0
        sh = len(a) / N if N else 0
        rows.append(dict(code=code, definition=defs.get(code, ""), n_posts=len(g), n_authors=len(a),
                         n_sources=g.source.nunique(), share=sh, ci_low=lo, ci_high=hi,
                         share_weighted=sw, robust=bool(sw >= 0.5 * sh)))
    out = pd.DataFrame(rows, columns=cols)
    return out.sort_values(["n_authors", "n_sources"], ascending=False).reset_index(drop=True)


def quotes(df, field, code, k=3):
    sub = explode(df, field)
    sub = sub[(sub.code == code) & sub.quote_verified & (sub.quote != "")]
    sub = sub.sort_values("confidence", ascending=False).drop_duplicates("author_hash")
    out, used = [], set()
    for _, r in sub.iterrows():  # diversify across sources first
        if r.source in used and len(sub) > k:
            continue
        used.add(r.source)
        out.append(dict(quote=r.quote, source=r.source, category=r.category, city=r.city or "n/s",
                        post_id=r.post_id))
        if len(out) == k:
            break
    return out


def tier(n_authors, n_sources, explicit_share, robust, t):
    if n_authors >= t["high_min_authors"] and n_sources >= t["high_min_sources"] and explicit_share >= 0.4 and robust:
        return "High"
    if n_authors >= t["medium_min_authors"] and n_sources >= 2:
        return "Medium"
    return "Low (hypothesis)"


# ------------------------------------------------------------------ main
def run(cfg):
    A = cfg["analysis"]
    df, hist = load(cfg)
    total_coded = len(df)
    clean_n = len(pd.read_csv(Path(cfg["paths"]["data_dir"]) / "processed" / "clean.csv",
                              usecols=["post_id"], keep_default_na=False))
    df = df[df.relevant]
    df, wmeta = add_weights(df, hist)
    uc = df[df.is_urban_company | df.source.isin(["play_store", "app_store"])]
    res = {"meta": {"coded_posts": total_coded, "clean_posts": clean_n,
                    "coded_share": round(total_coded / clean_n, 3) if clean_n else 0,
                    "relevant_posts": len(df), "uc_posts": len(uc),
                    "distinct_authors": int(df.author_hash.nunique()),
                    "coder": df.coder.iloc[0] if len(df) else "n/a",
                    "model": df.model.iloc[0] if len(df) else "n/a",
                    "coders": df.coder.value_counts().to_dict(),
                    "models": df.model.value_counts().to_dict(),
                    "prompt_hash": df.prompt_hash.iloc[0] if len(df) else "n/a",
                    "synthetic": bool(df.is_synthetic.astype(str).str.lower().eq("true").any()),
                    "quote_verified_rate": float(df.quote_verified.mean()) if len(df) else 0,
                    "by_source": df.source.value_counts().to_dict(), "weighting": wmeta}}
    excl = uc[uc.category == "instahelp_quick_housekeeping"]
    uc = uc[uc.category != "instahelp_quick_housekeeping"]  # InstaHelp excluded per metric definition
    res["meta"]["instahelp_excluded"] = len(excl)

    # Q1 expectations (post-completion)
    res["q1"] = prevalence(uc[uc.expectations.str.replace("nothing", "") != ""], "expectations", S.EXPECTATIONS)
    # Q2 need triggers + recurrence
    res["q2"] = prevalence(df[df.need_triggers != ""], "need_triggers", S.NEED_TRIGGERS)
    ri = df[~df.recurrence_interval.isin(["unspecified", "unknown"])]
    res["q2_interval"] = (ri.groupby(["category", "recurrence_interval"]).author_hash.nunique()
                          .reset_index(name="n_authors").sort_values("n_authors", ascending=False))
    trig_cat = explode(df[df.category != "unknown"], "need_triggers")
    res["q2_by_category"] = (trig_cat.groupby(["category", "code"]).author_hash.nunique()
                             .reset_index(name="n_authors").sort_values(["category", "n_authors"], ascending=[True, False]))
    # Q3 who/what they turn to next (+ same vs different service)
    res["q3"] = prevalence(df[df.turn_to != ""], "turn_to", S.TURN_TO)
    t3 = explode(df, "turn_to")
    res["q3_same_vs_diff"] = (t3[t3.next_need_type != "unspecified"].groupby(["next_need_type", "code"])
                              .author_hash.nunique().reset_index(name="n_authors")
                              .sort_values(["next_need_type", "n_authors"], ascending=[True, False]))
    # Q4 reasons, in their own words
    nr = uc[uc.return_status == "not_returned"]
    rt = uc[uc.return_status == "returned"]
    res["n_returned"], res["n_not_returned"] = len(rt), len(nr)
    res["q4_not"] = prevalence(nr, "reasons_not_return", S.REASONS_NOT_RETURN)
    res["q4_ret"] = prevalence(rt, "reasons_return", S.REASONS_RETURN)
    # Q5 outside the app
    off = df[df.turn_to.str.contains("local_provider|neighbour_or_friend|family|whatsapp_or_society_group|previous_pro_direct|google_search_or_maps|diy|brand_service_centre")]
    res["q5"] = prevalence(off, "turn_to", S.TURN_TO)
    res["q5"] = res["q5"][~res["q5"].code.isin(["urban_company_app", "other_platform"])]
    res["q5_offapp_pro_contact"] = int(uc[uc.offapp_direct_pro_contact].author_hash.nunique())
    # Q6 returners vs non-returners
    res["q6"] = compare_groups(uc)
    # Q7 segments
    res["q7"] = segments(uc, A)
    # Q8 unmet needs (clustered)
    res["q8"] = unmet(df, A)
    # silent-churner proxy: need-side analysis
    res["need_side"] = need_side(df)
    # opportunities, real problems and data-driven evals
    res["opps"] = opportunities(uc, nr, A)
    res["problems"] = problem_definitions(res["opps"])
    res["problem_summary"] = problem_summary(res, uc, nr, A)
    res["evals"] = evals(res, df, uc, nr, A, cfg)
    res["df"] = df
    res["evidence"] = evidence_log(res, df, uc, cfg)
    save(res, cfg)
    return res


# ------------------------------------------------------------------ Q6
def compare_groups(uc):
    st = uc[uc.return_status.isin(["returned", "not_returned"])].copy()
    st = st.sort_values("confidence", ascending=False).drop_duplicates("author_hash")
    nR, nN = (st.return_status == "returned").sum(), (st.return_status == "not_returned").sum()
    rows = []
    feats = {"category": None, "household_type": None, "discovery_channel": None, "city": None,
             "expectations": S.EXPECTATIONS, "need_triggers": S.NEED_TRIGGERS, "turn_to": S.TURN_TO}
    for f in feats:
        if feats[f] is None:
            ex = st[~st[f].isin(["unknown", ""])].copy()
            ex["code"] = ex[f]
        else:
            ex = explode(st, f)
        for code, g in ex.groupby("code"):
            a = (g.return_status == "returned").sum()
            c = (g.return_status == "not_returned").sum()
            if a + c < 4:
                continue
            b, d = nR - a, nN - c
            rr = ((a + .5) / (nR + 1)) / ((c + .5) / (nN + 1))
            p = fisher_exact([[a, b], [c, d]])[1]
            rows.append(dict(dimension=f, code=code, returned_with=int(a), returned_n=int(nR),
                             notreturned_with=int(c), notreturned_n=int(nN),
                             pct_returned=a / nR if nR else 0, pct_notreturned=c / nN if nN else 0,
                             rel_ratio=rr, p_value=p))
    out = pd.DataFrame(rows)
    return out.sort_values("p_value").reset_index(drop=True) if len(out) else out


# ------------------------------------------------------------------ Q7
def segments(uc, A):
    mc = A["min_cell"]
    rows = []
    known = uc[uc.return_status.isin(["returned", "not_returned"])]
    for dim in ["category", "city", "household_type", "discovery_channel"]:
        sub = uc[~uc[dim].isin(["unknown", ""])]
        for val, g in sub.groupby(dim):
            if g.author_hash.nunique() < mc:
                continue
            kn = known[known[dim] == val]
            nrs = g[g.return_status == "not_returned"]
            ex = explode(nrs, "reasons_not_return")
            top = (ex.groupby("code").author_hash.nunique().sort_values(ascending=False).head(3))
            rows.append(dict(dimension=dim, segment=val, n_authors=int(g.author_hash.nunique()),
                             observed_return_share=(kn.return_status == "returned").mean() if len(kn) >= mc else np.nan,
                             n_known_status=len(kn),
                             top_reasons_not_return="; ".join(f"{c} ({n})" for c, n in top.items())))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ Q8
def unmet(df, A):
    u = df[df.unmet_need.str.len() > 3].copy()
    cols = ["cluster", "label", "n_authors", "n_sources", "example_need", "example_quote"]
    if len(u) < 8:
        return pd.DataFrame(columns=cols)
    vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", min_df=1)
    X = vec.fit_transform(u.unmet_need + " " + u.own_words_reason)
    k = max(2, min(A["unmet_clusters"], len(u) // 4))
    km = KMeans(n_clusters=k, n_init=10, random_state=7).fit(X)
    u["cluster"] = km.labels_
    terms = np.array(vec.get_feature_names_out())
    rows = []
    for c in range(k):
        g = u[u.cluster == c]
        label = ", ".join(terms[km.cluster_centers_[c].argsort()[::-1][:4]])
        ex = g.unmet_need.value_counts().index[0]
        q = g[g.quote_verified & (g.quote != "")].sort_values("confidence", ascending=False)
        rows.append(dict(cluster=c, label=label, n_authors=g.author_hash.nunique(),
                         n_sources=g.source.nunique(), example_need=ex,
                         example_quote=q.quote.iloc[0] if len(q) else ""))
    return pd.DataFrame(rows, columns=cols).sort_values("n_authors", ascending=False)


# ------------------------------------------------------------------ need side
def need_side(df):
    """Silent-churner proxy: when a need arises (recommendation threads), is UC even in the set?"""
    ns = df[df.is_recommendation_request | df.journey_stage.isin(["need_trigger", "next_need"])]
    ns = ns[ns.category != "unknown"]
    if ns.empty:
        return pd.DataFrame(columns=["category", "n_authors", "uc_named_share"])
    g = ns.groupby("category").apply(lambda x: pd.Series({
        "n_authors": x.author_hash.nunique(),
        "uc_named_share": x.drop_duplicates("author_hash").uc_named_as_option.mean()}),
        include_groups=False).reset_index()
    return g.sort_values("n_authors", ascending=False)


# ------------------------------------------------------------------ opportunities
def opportunities(uc, nr, A):
    q = prevalence(nr, "reasons_not_return", S.REASONS_NOT_RETURN)
    if q.empty:
        return pd.DataFrame()
    base, disc = A["baseline_repeat_rate"], A["observed_to_population_discount"]
    ex_all = explode(nr, "reasons_not_return")
    rows = []
    for _, r in q.iterrows():
        if r.code == "other":
            continue
        ex = ex_all[ex_all.code == r.code].drop_duplicates("author_hash")
        explicit = (ex.return_evidence == "explicit").mean() if len(ex) else 0
        addr = A["addressability"].get(r.code, A["default_addressability"])
        effort = A["effort"].get(r.code, 2)
        conf = tier(r.n_authors, r.n_sources, explicit, r.robust, A["tiers"])
        qs = quotes(nr, "reasons_not_return", r.code, 1)
        top_cat = ex.category.value_counts().head(3)
        ptype = PROBLEM_TYPES.get(r.code, "addressable churn")
        is_problem = (r.code not in NON_PROBLEM | OUT_OF_SCOPE) and addr > 0 and not conf.startswith("Low")
        row = dict(opportunity=r.code, problem_statement=PROBLEM_STATEMENTS.get(r.code, r.definition),
                   problem_type=ptype, what_it_means=r.definition, n_authors=r.n_authors,
                   n_sources=r.n_sources,
                   share_of_nonreturners=r.share_weighted,
                   explicit_evidence_share=round(explicit, 3), addressability=addr, effort_1to3=effort,
                   confidence=conf,
                   top_categories="; ".join(f"{c} ({n})" for c, n in top_cat.items()),
                   evidence_quote=qs[0]["quote"] if qs else "",
                   evidence_source=qs[0]["source"] if qs else "",
                   recommended_solution=SOLUTIONS.get(r.code, ""),
                   suggested_experiment=EXPERIMENTS.get(r.code, ""),
                   is_real_problem=bool(is_problem))
        for sc, lift in A["lift_scenarios"].items():
            row[f"uplift_pp_{sc}"] = (1 - base) * r.share_weighted * disc * addr * lift * 100
        cf = A["confidence_factor"][conf.split(" ")[0]]
        row["priority_score"] = row["uplift_pp_base"] * cf / effort
        row["in_scope"] = "NO - pricing lever" if addr == 0 else "yes (customer-side)"
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("priority_score", ascending=False).reset_index(drop=True)
    out.insert(0, "rank", range(1, len(out) + 1))
    return out


# ------------------------------------------------------------------ real problem definition
def problem_definitions(opps):
    cols = ["rank", "problem", "problem_statement", "problem_type", "n_authors", "n_sources",
            "share_of_nonreturners", "explicit_evidence_share", "confidence", "addressability",
            "effort_1to3", "uplift_pp_base", "priority_score", "top_categories", "evidence_quote",
            "evidence_source", "recommended_solution", "suggested_experiment"]
    if opps is None or not len(opps):
        return pd.DataFrame(columns=cols)
    p = opps[opps.is_real_problem].copy() if "is_real_problem" in opps.columns else opps.copy()
    p = p.rename(columns={"opportunity": "problem"})
    for c in cols:
        if c not in p.columns:
            p[c] = ""
    return p[cols].reset_index(drop=True)


def problem_summary(res, uc, nr, A):
    opps = res.get("opps")
    n_nr = int(nr.author_hash.nunique())
    rows = []

    def add(metric, value, detail=""):
        rows.append(dict(metric=metric, value=value, detail=detail))

    add("uc_non_returners_analysed", n_nr, "Distinct authors coded as not returned")
    if opps is None or not len(opps):
        add("core_problem_statement", "Insufficient data to define a problem yet.",
            "Need more coded non-returner posts")
        return pd.DataFrame(rows, columns=["metric", "value", "detail"])
    real = opps[opps.is_real_problem] if "is_real_problem" in opps.columns else opps.iloc[0:0]
    top = real.iloc[0] if len(real) else opps.iloc[0]
    by = opps.set_index("opportunity")

    def share(code):
        return float(by["share_of_nonreturners"].get(code, 0.0))

    if len(real):
        ex_nr = explode(nr, "reasons_not_return")
        addr_authors = ex_nr[ex_nr.code.isin(set(real["opportunity"]))].author_hash.nunique()
        addressable = addr_authors / n_nr if n_nr else 0.0
    else:
        addressable = 0.0
    add("real_problems_found", int(len(real)), "Addressable themes with Medium/High confidence")
    add("top_problem", str(top["opportunity"]), str(top.get("problem_statement", "")))
    add("top_problem_share_of_nonreturners", round(float(top["share_of_nonreturners"]), 3),
        f"{int(top['n_authors'])} authors, {top['confidence']}")
    add("addressable_churn_share", round(addressable, 3),
        "Share of non-returners explained by addressable problems")
    add("no_new_need_share", round(share("no_new_need_yet"), 3),
        "Not a failure - no need in the window")
    add("pricing_out_of_scope_share", round(share("price_perceived_higher"), 3),
        "Recorded but not a product lever")
    add("moved_context_share", round(share("moved_or_context_change"), 3), "Not addressable")
    ns = res.get("need_side")
    if ns is not None and len(ns):
        w = ns["n_authors"]
        overall = float((ns["uc_named_share"] * w).sum() / w.sum()) if w.sum() else 0.0
        add("uc_named_in_need_moments", round(overall, 3),
            "Weighted share of need/recommendation moments where UC is named")
    core = (f"{float(top['share_of_nonreturners']):.0%} of non-returners point to: "
            f"{top.get('problem_statement', top['opportunity'])} "
            f"Solving it is estimated to add {float(top['uplift_pp_base']):.2f} pp to the 90-day "
            "repeat rate (base scenario; assumptions in config.yaml).")
    add("core_problem_statement", core, "Data-driven headline")
    add("recommended_focus", str(top.get("recommended_solution", "")), "Highest-priority solution area")
    return pd.DataFrame(rows, columns=["metric", "value", "detail"])


# ------------------------------------------------------------------ data-driven evals
def _grade(pass_cond, warn_cond):
    return "PASS" if pass_cond else ("WARN" if warn_cond else "FAIL")


def evals(res, df, uc, nr, A, cfg):
    m = res["meta"]
    rows = []

    def add(category, metric, value, target, status, interpretation):
        rows.append(dict(category=category, metric=metric, value=value, target=target,
                         status=status, interpretation=interpretation))

    coded, rel, ucn, authors = m["coded_posts"], m["relevant_posts"], m["uc_posts"], m["distinct_authors"]
    add("Data volume", "coded_posts", coded, ">= 500", _grade(coded >= 500, coded >= 200),
        "Total posts successfully coded by the AI coder")
    share = m.get("coded_share", 0)
    add("Coverage", "coded_share_of_clean", share, ">= 0.95",
        _grade(share >= 0.95, share >= 0.80),
        f"{coded} of {m.get('clean_posts', coded)} collected posts coded")
    coders = m.get("coders", {})
    heur = float(coders.get("heuristic", 0)) / coded if coded else 0.0
    add("Coding quality", "heuristic_fallback_share", round(heur, 3), "0",
        "PASS" if heur == 0 else "FAIL",
        "Share coded by keyword rules instead of an LLM (not valid evidence)")
    if len(coders) > 1:
        add("Coding quality", "coder_mix", "mixed", "single coder", "WARN",
            f"Coders used: {coders}. Findings pool comparable LLM codings.")
    add("Data volume", "relevant_posts", rel, ">= 300", _grade(rel >= 300, rel >= 100),
        "Posts the coder judged relevant to home services")
    add("Data volume", "uc_related_posts", ucn, ">= 200", _grade(ucn >= 200, ucn >= 80),
        "UC-related posts used for repeat-booking analysis")
    add("Data volume", "distinct_authors", authors, ">= 200", _grade(authors >= 200, authors >= 80),
        "Breadth control: one vote per author")
    n_src = len(m["by_source"])
    add("Coverage", "sources_present", n_src, ">= 3", _grade(n_src >= 3, n_src >= 2),
        f"Sources: {m['by_source']}")
    dates = pd.to_datetime(df["date"], errors="coerce")
    span = int((dates.max() - dates.min()).days) if dates.notna().any() else 0
    add("Coverage", "date_span_days", span, ">= 180", _grade(span >= 180, span >= 60),
        "History covered by the collected posts")
    qv = m["quote_verified_rate"]
    add("Coding quality", "quote_verification_rate", round(qv, 3), ">= 0.90",
        _grade(qv >= 0.90, qv >= 0.75), "Share of quotes that are verbatim substrings of the post")
    conf = df["confidence"] if "confidence" in df else pd.Series([], dtype=float)
    mc = float(conf.mean()) if len(conf) else 0.0
    add("Coding quality", "mean_confidence", round(mc, 3), ">= 0.70",
        _grade(mc >= 0.70, mc >= 0.55), "Average coder self-confidence")
    hc = float((conf >= 0.7).mean()) if len(conf) else 0.0
    add("Coding quality", "high_confidence_share", round(hc, 3), ">= 0.50",
        _grade(hc >= 0.50, hc >= 0.30), "Share of codings with confidence >= 0.7")
    add("Coding quality", "real_data", "no" if m["synthetic"] else "yes", "yes",
        "FAIL" if m["synthetic"] else "PASS", "Synthetic demo data cannot support real findings")
    vp = Path(cfg["paths"]["data_dir"]) / "validation" / "validation_report.json"
    if vp.exists():
        try:
            val = json.loads(vp.read_text(encoding="utf-8"))
            ks = [v["kappa"] for v in val.get("single", {}).values() if v.get("kappa") is not None]
            k = sum(ks) / len(ks) if ks else 0.0
            nlab = val.get("n_labelled", 0)
        except (ValueError, KeyError):
            k, nlab = 0.0, 0
        add("Validation", "human_validation_kappa", round(k, 3), ">= 0.60",
            _grade(k >= 0.60, k >= 0.40), f"Blind hand-labelled agreement, n={nlab}")
    else:
        add("Validation", "human_validation_kappa", "not run", ">= 0.60", "WARN",
            "No blind human labels yet; run python -m engine.validate sample")
    ap = Path(cfg["paths"]["data_dir"]) / "validation" / "model_agreement.json"
    if ap.exists():
        try:
            ag = json.loads(ap.read_text(encoding="utf-8"))
            ks = [v["kappa"] for v in ag.values() if v.get("kappa") is not None]
            k = min(ks) if ks else 0.0
        except (ValueError, KeyError):
            k = 0.0
        add("Validation", "model_agreement_min_kappa", round(k, 3), ">= 0.50",
            _grade(k >= 0.50, k >= 0.35), "Agreement with a second coder/model")
    else:
        add("Validation", "model_agreement_min_kappa", "not run", ">= 0.50", "WARN",
            "Optional second-model comparison not run")
    add("Bias control", "rating_reweighting",
        "applied" if m["weighting"]["applied"] else "not applied", "applied",
        "PASS" if m["weighting"]["applied"] else "FAIL",
        "Play Store re-weighted to the store's true star mix")
    q4 = res["q4_not"]
    if len(q4):
        robust = float(q4.head(8)["robust"].mean())
        add("Bias control", "robust_top_themes_share", round(robust, 3), ">= 0.60",
            _grade(robust >= 0.60, robust >= 0.40),
            "Top non-return themes that survive rating re-weighting")
    opps = res.get("opps")
    if opps is not None and len(opps):
        exp = float(opps.head(5)["explicit_evidence_share"].mean())
        add("Bias control", "explicit_evidence_top_opps", round(exp, 3), ">= 0.40",
            _grade(exp >= 0.40, exp >= 0.20), "Top opportunities backed by explicit statements")
        real = opps[opps.is_real_problem]
        if len(real):
            ex_nr = explode(nr, "reasons_not_return")
            addr = ex_nr[ex_nr.code.isin(set(real["opportunity"]))].author_hash.nunique()
            addr = addr / max(1, nr.author_hash.nunique())
        else:
            addr = 0.0
        add("Opportunity", "addressable_churn_share", round(addr, 3), ">= 0.30",
            _grade(addr >= 0.30, addr >= 0.15),
            "Share of non-returners with at least one addressable problem")
        add("Opportunity", "real_problems", int(len(real)), ">= 2",
            _grade(len(real) >= 2, len(real) >= 1), "Addressable Medium/High-confidence problems")
        in_scope = int(opps["in_scope"].str.startswith("yes").sum())
        add("Opportunity", "in_scope_opportunities", in_scope, ">= 3",
            _grade(in_scope >= 3, in_scope >= 1), "Customer-side, non-pricing opportunities")
        med = int(opps["confidence"].isin(["High", "Medium"]).sum())
        add("Opportunity", "medium_high_confidence_opps", med, ">= 1",
            _grade(med >= 1, True), "Opportunities with Medium or High confidence")
        top_up = float(real.iloc[0]["uplift_pp_base"]) if len(real) else 0.0
        add("Opportunity", "top_problem_base_uplift_pp", round(top_up, 2), "info",
            "PASS" if top_up > 0 else "WARN", "Estimated base-scenario uplift of the top problem")
    q6 = res["q6"]
    sig = int((q6["p_value"] < 0.05).sum()) if len(q6) else 0
    add("Statistics", "significant_return_differences_p05", sig, ">= 3",
        _grade(sig >= 3, sig >= 1), "Feature differences that pass Fisher exact p<0.05")
    cats = uc[~uc.category.isin(["unknown"])].groupby("category").author_hash.nunique()
    breadth = int((cats >= A["tiers"]["medium_min_authors"]).sum())
    add("Statistics", "categories_with_medium_breadth", breadth, ">= 2",
        _grade(breadth >= 2, breadth >= 1), "Categories with enough authors to compare")
    ns = res.get("need_side")
    if ns is not None and len(ns):
        w = ns["n_authors"]
        overall = float((ns["uc_named_share"] * w).sum() / w.sum()) if w.sum() else 0.0
        add("Silent churn", "uc_named_in_need_moments", round(overall, 3), "info",
            "PASS" if overall >= 0.50 else "WARN",
            "When a need arises, how often UC is in the consideration set")
    statuses = [r["status"] for r in rows]
    npass, nwarn, nfail = statuses.count("PASS"), statuses.count("WARN"), statuses.count("FAIL")
    grade = "PASS" if nfail == 0 and nwarn <= 3 else ("WARN" if nfail <= 2 else "FAIL")
    add("Overall", "checks_passed", npass, "", "PASS" if npass else "WARN", "Automated checks passed")
    add("Overall", "checks_warned", nwarn, "", "PASS" if nwarn == 0 else "WARN",
        "Checks needing attention")
    add("Overall", "checks_failed", nfail, "", "PASS" if nfail == 0 else ("WARN" if nfail <= 2 else "FAIL"),
        "Checks that failed")
    add("Overall", "overall_grade", grade, "", grade,
        "PASS = no failures and few warnings; WARN = usable with caveats; FAIL = not decision-grade")
    return pd.DataFrame(rows, columns=["category", "metric", "value", "target", "status", "interpretation"])


# ------------------------------------------------------------------ evidence log
def evidence_log(res, df, uc, cfg):
    vp = Path(cfg["paths"]["data_dir"]) / "validation" / "validation_report.json"
    val = json.loads(vp.read_text(encoding="utf-8")) if vp.exists() else None
    vtxt = ("Hand-validated: " + "; ".join(f"{k}: kappa={v.get('kappa'):.2f}" for k, v in val["single"].items()
                                           if v.get("kappa") is not None)) if val else "NOT YET VALIDATED - run validate"
    m = res["meta"]
    rows = []
    sections = [("Q1 expectations", "q1", "expectations", uc), ("Q2 need triggers", "q2", "need_triggers", df),
                ("Q3 next-need destination", "q3", "turn_to", df),
                ("Q4 reasons NOT returning", "q4_not", "reasons_not_return", uc[uc.return_status == "not_returned"]),
                ("Q4 reasons returning", "q4_ret", "reasons_return", uc[uc.return_status == "returned"])]
    for qn, key, field, sub in sections:
        for _, r in res[key].head(8).iterrows():
            sd = explode(sub, field)
            sd = sd[sd.code == r.code].drop_duplicates("author_hash")
            expl = (sd.return_evidence == "explicit").mean() if len(sd) else 0
            qs = quotes(sub, field, r.code, 3)
            seg = sd.category.value_counts().head(3).to_dict()
            rows.append(dict(
                question=qn, insight=r.code, definition=r.definition, posts=r.n_posts, distinct_authors=r.n_authors,
                sources=", ".join(sorted(sd.source.unique())), share=round(r.share, 3),
                share_ci=f"{r.ci_low:.2f}-{r.ci_high:.2f}", share_rating_weighted=round(r.share_weighted, 3),
                explicit_evidence_share=round(expl, 2), top_categories=json.dumps(seg),
                confidence=tier(r.n_authors, r.n_sources, expl, r.robust, cfg["analysis"]["tiers"]),
                coder=m["coder"], model=m["model"], prompt_hash=m["prompt_hash"],
                quotes_verbatim=" || ".join(f'"{x["quote"]}" [{x["source"]}]' for x in qs),
                quote_post_ids=",".join(x["post_id"] for x in qs), validation=vtxt,
                known_bias=("Play Store re-weighted to true star mix; other sources unweighted. "
                            "Silent non-returners unobserved; non-returner evidence is self-reported."),
                synthetic_data=m["synthetic"]))
    return pd.DataFrame(rows)


def save(res, cfg):
    out = Path(cfg["paths"]["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out / "analysis_tables.xlsx") as xw:
        for k, v in res.items():
            if isinstance(v, pd.DataFrame) and k != "df" and not v.empty:
                v.to_excel(xw, sheet_name=k[:30], index=False)
    res["evidence"].to_csv(out / "ai_evidence_log.csv", index=False)
    res["df"].drop(columns=["text"]).to_csv(out / "coded_posts_full.csv", index=False)
