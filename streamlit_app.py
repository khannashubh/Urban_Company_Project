"""Streamlit UI for the Urban Company repeat-booking discovery engine."""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from engine.env import ROOT, free_model_key, load_env

load_env()

st.set_page_config(page_title="UC Discovery Engine", layout="wide")

MODES = {
    "Demo (synthetic data, no API cost)": ["--demo"],
    "Pilot (LLM, first N cleaned posts)": "pilot",
    "Full run (reuse collected data, LLM)": ["--skip-collect"],
    "Full run (collect fresh, then LLM)": [],
}
DESTRUCTIVE = {"Demo (synthetic data, no API cost)", "Full run (collect fresh, then LLM)"}
SOURCE_LABELS = {
    "play_store": "Play Store reviews",
    "app_store": "App Store reviews",
    "youtube": "YouTube comments",
    "trustpilot": "Trustpilot (manual CSV)",
    "consumer_complaints": "Consumer complaint forums (manual CSV)",
    "manual_import": "Other manual CSV imports",
}
BUILTIN_SOURCES = {"play_store", "app_store", "youtube"}


def load_config():
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}


def get_dirs(cfg):
    paths = cfg.get("paths", {})
    return ROOT / paths.get("data_dir", "data"), ROOT / paths.get("output_dir", "outputs")


def execute(cmd):
    proc = subprocess.Popen(
        [str(x) for x in cmd],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    box = st.empty()
    lines = []
    for line in proc.stdout:
        lines.append(line.rstrip())
        box.code("\n".join(lines[-120:]))
    return proc.wait(), "\n".join(lines)


def row_count(path):
    with path.open(encoding="utf-8", errors="replace") as fh:
        return max(0, sum(1 for _ in fh) - 1)


def download_csv(df, label, filename):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=filename,
                       mime="text/csv", width="stretch")


def read_sheet(excel, name):
    if not excel.exists():
        return None
    try:
        book = pd.ExcelFile(excel)
        if name not in book.sheet_names:
            return None
        out = pd.read_excel(excel, sheet_name=name)
        for c in out.columns:
            if out[c].dtype == object:
                s = out[c].dropna()
                if s.map(type).nunique() > 1:
                    out[c] = out[c].astype(str)
        return out
    except (ValueError, OSError):
        return None


STATUS_STYLE = {"PASS": "background-color: #d1f2d9", "WARN": "background-color: #fff3cd",
                "FAIL": "background-color: #f8d7da"}


def style_status(df):
    if "status" not in df.columns:
        return df
    styler = df.style
    color_fn = getattr(styler, "map", None) or getattr(styler, "applymap")
    return color_fn(lambda v: STATUS_STYLE.get(str(v), ""), subset=["status"])


def metric_from(summary, name, default="-"):
    if summary is None or "metric" not in summary.columns:
        return default
    row = summary[summary["metric"] == name]
    return row.iloc[0]["value"] if len(row) else default


cfg = load_config()
DATA, OUTPUTS = get_dirs(cfg)
CONFIG_FILE = ROOT / "config.yaml"

st.title("Urban Company - Repeat-Booking Discovery Engine")
st.caption("Collect -> Clean -> AI-Code -> Quantify/De-bias -> Validate -> Report")

with st.sidebar:
    st.header("Run controls")
    provider = cfg.get("coding", {}).get("provider", "freemodel")
    if provider == "freemodel":
        fm = cfg.get("coding", {}).get("freemodel", {})
        model_label = fm.get("model", "gpt-6-luna")
        fallbacks = fm.get("fallback_models") or []
        key_state = "key loaded" if free_model_key() else "KEY MISSING in .env"
        extra = f" - {key_state}"
        if fallbacks:
            extra += f" | fallbacks: {', '.join(fallbacks)}"
    else:
        model_label = cfg["model"]
        extra = " (no API key)"
    st.caption(f"AI engine: `{provider}` - `{model_label}`{extra}")
    mode = st.selectbox("Mode", list(MODES))
    limit = st.number_input("Pilot post limit", min_value=10, max_value=5000, value=300, step=50) \
        if mode == "Pilot (LLM, first N cleaned posts)" else 300
    heuristic = st.checkbox("Keyword coder instead of the AI model (testing only)")
    if heuristic:
        st.warning("Keyword-coded results are not valid evidence.")
    confirmed = True
    if mode in DESTRUCTIVE:
        confirmed = st.checkbox("I understand this replaces data/ and outputs/")
    cmd = [sys.executable, ROOT / "run_pipeline.py"]
    if mode == "Pilot (LLM, first N cleaned posts)":
        cmd += ["--limit", str(int(limit))]
    spec = MODES[mode]
    if isinstance(spec, list):
        cmd += spec
    if heuristic:
        cmd += ["--heuristic"]
    if st.button("Run pipeline", type="primary", width="stretch", disabled=not confirmed):
        with st.spinner("Running pipeline..."):
            code, log = execute(cmd)
        st.session_state["last_run"] = {"mode": mode, "code": code, "log": log}
        if code == 0:
            st.success("Pipeline finished. See the Report and Tables tabs.")
        else:
            st.error(f"Pipeline failed with exit code {code}. Check the Run tab log.")
    st.divider()
    st.subheader("Data sources")
    clean_path = DATA / "processed" / "clean.csv"
    source_counts = (pd.read_csv(clean_path, usecols=["source"], keep_default_na=False)["source"]
                     .value_counts().to_dict()) if clean_path.exists() else {}
    other_sources = {k: v for k, v in source_counts.items() if k not in SOURCE_LABELS}
    sources_cfg = cfg.get("sources", {})
    for key, label in SOURCE_LABELS.items():
        scfg = sources_cfg.get(key, {})
        enabled = bool(scfg.get("enabled", False)) if isinstance(scfg, dict) else False
        path_hint = f" (`{scfg.get('dir', '')}`)" if isinstance(scfg, dict) and scfg.get("dir") else ""
        st.write(f"**{label}**{path_hint} - {'enabled' if enabled else 'disabled'}")
    if other_sources:
        st.caption("Other sources: " + ", ".join(sorted(other_sources)))

tab_run, tab_problems, tab_opps, tab_evals, tab_report, tab_ask, tab_tables, tab_data, tab_validate = st.tabs(
    ["Run", "Problems", "Opportunities", "Evals", "Report", "Ask", "Tables & evidence", "Data & config", "Validate"])

with tab_run:
    st.markdown("""
    | Mode | What it does |
    |---|---|
    | Demo | Deletes `data/` working folders, generates synthetic posts, keyword-codes them. No API cost, not real findings. |
    | Pilot | LLM-codes only the first N cleaned posts. Use this to inspect quotes before a full run. |
    | Full (reuse) | LLM-codes everything already in `data/raw` after re-cleaning. |
    | Full (collect) | Re-collects from configured sources, then LLM-codes everything. Slowest and uses the most API credits. |
    """)
    c1, c2, c3 = st.columns(3)
    clean_csv = DATA / "processed" / "clean.csv"
    coded_csv = DATA / "coded" / "coded.csv"
    report_file = OUTPUTS / "discovery_report.md"
    c1.metric("Clean posts", row_count(clean_csv) if clean_csv.exists() else 0)
    c2.metric("Coded posts", row_count(coded_csv) if coded_csv.exists() else 0)
    c3.metric("Report updated", datetime.fromtimestamp(report_file.stat().st_mtime).astimezone()
              .strftime("%Y-%m-%d %H:%M") if report_file.exists() else "never")
    last = st.session_state.get("last_run")
    if last:
        st.subheader(f"Last run: {last['mode']}")
        if last["code"] == 0:
            st.success("Exit code 0")
        else:
            st.error(f"Exit code {last['code']}")
        st.code(last["log"], language="text")
    else:
        st.info("Choose a mode in the sidebar and click Run pipeline.")

with tab_problems:
    excel = OUTPUTS / "analysis_tables.xlsx"
    summary = read_sheet(excel, "problem_summary")
    problems = read_sheet(excel, "problems")
    if summary is None and problems is None:
        st.info("No problem analysis yet. Run the pipeline first.")
    else:
        st.subheader("Real problem definition (data-driven)")
        headline = metric_from(summary, "core_problem_statement")
        if headline != "-":
            st.success(str(headline))
        pc1, pc2, pc3, pc4 = st.columns(4)
        pc1.metric("Non-returners analysed", metric_from(summary, "uc_non_returners_analysed"))
        pc2.metric("Real problems", metric_from(summary, "real_problems_found"))
        addr = metric_from(summary, "addressable_churn_share")
        pc3.metric("Addressable churn", f"{float(addr) * 100:.0f}%" if str(addr) != "-" else "-")
        pc4.metric("Top problem", str(metric_from(summary, "top_problem")))
        if summary is not None and len(summary):
            st.dataframe(summary, width="stretch", hide_index=True)
        if problems is not None and len(problems):
            st.subheader("Ranked real problems")
            conf_opts = sorted(problems["confidence"].dropna().unique()) if "confidence" in problems.columns else []
            selected = st.multiselect("Confidence", conf_opts, default=conf_opts)
            view = problems[problems["confidence"].isin(selected)] if selected else problems
            show = [c for c in ["rank", "problem", "problem_statement", "n_authors", "n_sources",
                                "share_of_nonreturners", "explicit_evidence_share", "confidence",
                                "uplift_pp_base", "priority_score"] if c in view.columns]
            table = view[show].copy()
            for c in ("share_of_nonreturners", "explicit_evidence_share"):
                if c in table.columns:
                    table[c] = (pd.to_numeric(table[c], errors="coerce") * 100).round(1)
            st.dataframe(table, width="stretch", hide_index=True)
            for _, r in view.iterrows():
                share = float(r.get("share_of_nonreturners", 0) or 0)
                with st.expander(f"{r.get('rank', '')}. {r.get('problem', '')} - {share:.0%} of non-returners"):
                    st.write(r.get("problem_statement", ""))
                    if r.get("evidence_quote"):
                        st.markdown(f"> {r['evidence_quote']}  \n- {r.get('evidence_source', '')}")
                    st.write("**Recommended solution:**", r.get("recommended_solution", ""))
                    st.write("**Suggested experiment:**", r.get("suggested_experiment", ""))
                    st.caption(f"Authors: {r.get('n_authors')} | sources: {r.get('n_sources')} | "
                               f"confidence: {r.get('confidence')} | base uplift: {float(r.get('uplift_pp_base', 0) or 0):.2f} pp")
            download_csv(view, "Download problems", "problems.csv")

with tab_opps:
    excel = OUTPUTS / "analysis_tables.xlsx"
    opps = read_sheet(excel, "opps")
    if opps is None or not len(opps):
        st.info("No opportunities yet. Run the pipeline first.")
    else:
        st.subheader("Opportunities (ranked)")
        in_scope = int(opps["in_scope"].astype(str).str.startswith("yes").sum()) if "in_scope" in opps.columns else 0
        med = int(opps["confidence"].isin(["High", "Medium"]).sum()) if "confidence" in opps.columns else 0
        top_uplift = float(pd.to_numeric(opps["uplift_pp_base"], errors="coerce").max()) \
            if "uplift_pp_base" in opps.columns else 0
        oc1, oc2, oc3, oc4 = st.columns(4)
        oc1.metric("Opportunities", len(opps))
        oc2.metric("In scope", in_scope)
        oc3.metric("High/Medium confidence", med)
        oc4.metric("Top base uplift", f"{top_uplift:.2f} pp")
        if "uplift_pp_base" in opps.columns:
            chart = (pd.to_numeric(opps["uplift_pp_base"], errors="coerce")
                     .set_axis(opps["opportunity"]).sort_values(ascending=False))
            st.bar_chart(chart)
        show = [c for c in ["rank", "opportunity", "problem_type", "n_authors", "share_of_nonreturners",
                            "confidence", "addressability", "effort_1to3", "uplift_pp_low", "uplift_pp_base",
                            "uplift_pp_high", "priority_score", "in_scope"] if c in opps.columns]
        table = opps[show].copy()
        if "share_of_nonreturners" in table.columns:
            table["share_of_nonreturners"] = (pd.to_numeric(table["share_of_nonreturners"], errors="coerce") * 100).round(1)
        st.dataframe(table, width="stretch", hide_index=True)
        for _, r in opps.head(10).iterrows():
            with st.expander(f"{r.get('rank', '')}. {r.get('opportunity', '')}"):
                st.write("**Problem:**", r.get("problem_statement", ""))
                st.write("**Recommended solution:**", r.get("recommended_solution", ""))
                st.write("**Suggested experiment:**", r.get("suggested_experiment", ""))
                if r.get("evidence_quote"):
                    st.markdown(f"> {r['evidence_quote']}  \n- {r.get('evidence_source', '')}")
        download_csv(opps, "Download opportunities", "opportunities.csv")

with tab_evals:
    excel = OUTPUTS / "analysis_tables.xlsx"
    evals = read_sheet(excel, "evals")
    if evals is None or not len(evals):
        st.info("No evals yet. Run the pipeline first.")
    else:
        st.subheader("Data-driven evaluations")
        overall = evals[evals["category"] == "Overall"] if "category" in evals.columns else evals.iloc[0:0]
        grade = metric_from(overall, "overall_grade", "-")
        statuses = evals["status"].astype(str) if "status" in evals.columns else pd.Series([], dtype=str)
        ec1, ec2, ec3, ec4 = st.columns(4)
        ec1.metric("Overall grade", str(grade))
        ec2.metric("Passed", int((statuses == "PASS").sum()))
        ec3.metric("Warnings", int((statuses == "WARN").sum()))
        ec4.metric("Failed", int((statuses == "FAIL").sum()))
        cats = sorted(evals["category"].dropna().unique()) if "category" in evals.columns else []
        chosen = st.multiselect("Filter category", cats, default=cats)
        view = evals[evals["category"].isin(chosen)] if chosen else evals
        st.dataframe(style_status(view), width="stretch", hide_index=True)
        download_csv(evals, "Download evals", "evals.csv")

with tab_report:
    if not report_file.exists():
        st.info("No report yet. Run the pipeline first.")
    else:
        text = report_file.read_text(encoding="utf-8")
        if "NOT REAL FINDINGS" in text:
            st.warning("This report is from synthetic data or the keyword coder - not real findings.")
        st.markdown(text)
        st.download_button("Download report", text.encode("utf-8"), file_name="discovery_report.md",
                           mime="text/markdown", width="stretch")

with tab_ask:
    st.subheader("Ask the discovery engine a question")
    st.caption("Answers are grounded only in the analysed outputs: the report, analysis tables, "
               "evidence log and config assumptions. Nothing else is sent to the model.")
    analysis_excel = OUTPUTS / "analysis_tables.xlsx"
    report_file = OUTPUTS / "discovery_report.md"
    if not analysis_excel.exists() and not report_file.exists():
        st.info("No analysis yet. Run the pipeline first, then ask questions here.")
    else:
        examples = [
            "What is the top reason customers do not rebook, and how big is it?",
            "Why do customers in Bangalore stop using Urban Company?",
            "Which problems should we solve first, and what uplift is estimated?",
            "What do customers expect after a booking is completed?",
            "Is the data decision-grade? Summarise validation and bias controls.",
        ]
        with st.expander("Example questions"):
            for ex in examples:
                st.markdown(f"- {ex}")
        question = st.text_area("Your question", placeholder=examples[0], height=90)
        if st.button("Answer question", type="primary", width="stretch",
                     disabled=not question.strip()):
            with st.spinner("Reading the analysed data and writing an answer..."):
                try:
                    from engine.qa import answer as answer_question
                    st.session_state["last_answer"] = answer_question(question, cfg)
                except Exception as ex:
                    st.session_state.pop("last_answer", None)
                    st.error(f"Could not answer: {ex}")
        res = st.session_state.get("last_answer")
        if res:
            if res["context"].get("synthetic"):
                st.warning("This answer is based on synthetic or heuristic-coded data - "
                           "not real findings.")
            st.markdown(res["answer"])
            st.caption(f"Model: `{res['model']}` | context: {res['context']['chars']:,} chars "
                       f"from {len(res['context']['sheets'])} tables | {res['elapsed_s']}s")

with tab_tables:
    excel = OUTPUTS / "analysis_tables.xlsx"
    if not excel.exists():
        st.info("No analysis tables yet. Run the pipeline first.")
    else:
        book = pd.ExcelFile(excel)
        sheet = st.selectbox("Analysis sheet", book.sheet_names)
        table = pd.read_excel(excel, sheet_name=sheet)
        st.dataframe(table, width="stretch", hide_index=True)
        download_csv(table, f"Download {sheet} as CSV", f"{sheet}.csv")
    st.divider()
    evidence_file = OUTPUTS / "ai_evidence_log.csv"
    if evidence_file.exists():
        st.subheader("AI Evidence Log")
        evidence = pd.read_csv(evidence_file, keep_default_na=False)
        if len(evidence):
            questions = st.multiselect("Filter by question", sorted(evidence["question"].unique()))
            confidences = st.multiselect("Filter by confidence", sorted(evidence["confidence"].unique()))
            if questions:
                evidence = evidence[evidence["question"].isin(questions)]
            if confidences:
                evidence = evidence[evidence["confidence"].isin(confidences)]
        st.dataframe(evidence, width="stretch", hide_index=True)
        download_csv(evidence, "Download evidence log", "ai_evidence_log.csv")
    st.divider()
    coded_file = OUTPUTS / "coded_posts_full.csv"
    if coded_file.exists():
        st.subheader("Coded posts")
        coded = pd.read_csv(coded_file, keep_default_na=False)
        if len(coded):
            sources = st.multiselect("Filter by source", sorted(coded["source"].unique()))
            if sources:
                coded = coded[coded["source"].isin(sources)]
        show_cols = [c for c in ["post_id", "source", "category", "return_status", "return_evidence",
                                 "sentiment", "confidence", "quote", "quote_verified", "coder", "model",
                                 "text"] if c in coded.columns]
        st.dataframe(coded[show_cols], width="stretch", hide_index=True)
        download_csv(coded, "Download coded posts", "coded_posts_full.csv")

with tab_data:
    clean_report = DATA / "processed" / "clean_report.json"
    if clean_report.exists():
        st.subheader("Last clean report")
        st.json(json.loads(clean_report.read_text(encoding="utf-8")))
    st.subheader("Data inventory")
    inventory = []
    for folder in ("raw", "processed", "coded", "meta", "validation"):
        folder_path = DATA / folder
        if not folder_path.exists():
            continue
        for f in sorted(folder_path.iterdir()):
            if f.is_file():
                inventory.append({"folder": folder, "file": f.name,
                                  "rows": row_count(f) if f.suffix in (".csv", ".jsonl") else None,
                                  "kb": round(f.stat().st_size / 1024, 1)})
    st.dataframe(pd.DataFrame(inventory), width="stretch", hide_index=True)
    if coded_csv.exists():
        flags = pd.read_csv(coded_csv, keep_default_na=False, usecols=["is_synthetic"]) \
            if "is_synthetic" in pd.read_csv(coded_csv, nrows=0).columns else None
        if flags is not None and flags["is_synthetic"].astype(str).str.lower().eq("true").any():
            st.warning("Coded data contains SYNTHETIC posts. Do not use its numbers as findings.")
    st.subheader("config.yaml")
    st.caption("Changing assumptions here affects opportunity sizing; see README.md before saving.")
    edited = st.text_area("Configuration", CONFIG_FILE.read_text(encoding="utf-8"), height=380)
    if st.button("Save config", width="stretch"):
        try:
            yaml.safe_load(edited)
        except yaml.YAMLError as ex:
            st.error(f"Invalid YAML: {ex}")
        else:
            CONFIG_FILE.write_text(edited, encoding="utf-8")
            st.success("config.yaml saved. The next run will use it.")
            st.rerun()

with tab_validate:
    st.markdown("""
    1. Generate a blind sample, hand-label the six `human_*` columns in `data/validation/to_label.csv`,
       then score it against the AI coding.
    """)
    vdir = DATA / "validation"
    st.subheader("Human validation")
    n = st.number_input("Sample size", min_value=10, max_value=2000, value=100, step=10)
    vc1, vc2 = st.columns(2)
    if vc1.button("Generate blind sample", width="stretch"):
        with st.spinner("Sampling..."):
            code, log = execute([sys.executable, "-m", "engine.validate", "sample", "--n", str(int(n))])
        st.code(log, language="text")
        if code != 0:
            st.error(f"Sampling failed with exit code {code}")
    sample_file = vdir / "to_label.csv"
    if sample_file.exists():
        st.download_button("Download to_label.csv", sample_file.read_bytes(), file_name="to_label.csv",
                           mime="text/csv", width="stretch")
    if vc2.button("Score labels", width="stretch"):
        with st.spinner("Scoring..."):
            code, log = execute([sys.executable, "-m", "engine.validate", "score"])
        st.code(log, language="text")
        if code != 0:
            st.error(f"Scoring failed with exit code {code}")
    vreport = vdir / "validation_report.json"
    if vreport.exists():
        st.subheader("Validation report")
        st.json(json.loads(vreport.read_text(encoding="utf-8")))
