"""Stage 7 - ASK: answer a free-form question from everything the engine analysed.

The question is answered by the same LLM providers used for coding, but grounded only
in the analysed outputs: ``discovery_report.md``, every sheet in ``analysis_tables.xlsx``,
``ai_evidence_log.csv`` and the analysis assumptions in ``config.yaml``. Nothing is sent
to the model except those outputs and the question.
"""
import argparse
import time
from pathlib import Path

import pandas as pd
import yaml

from .coder import build_coder
from .env import ROOT, load_env

# The synthesised tables that matter most for answering business questions, first.
SHEET_PRIORITY = [
    "problem_summary", "problems", "opps", "evals", "q1", "q2", "q3", "q4_not",
    "q4_ret", "q5", "q6", "q7", "q8", "need_side", "q2_interval", "q2_by_category",
    "q3_same_vs_diff", "evidence",
]

EVIDENCE_COLS = [
    "question", "insight", "definition", "distinct_authors", "sources", "share",
    "confidence", "top_categories", "quotes_verbatim", "validation",
]

SYSTEM_PROMPT = """You are the analyst behind the Urban Company Repeat-Booking Discovery Engine.
You answer business questions using ONLY the analysis data supplied in the user message:
the discovery report, the quantified analysis tables, the analysis assumptions and the
AI evidence log.

RULES
1. Ground every claim in the supplied data. Quote the numbers, segments or verbatim customer
   quotes you used and name the source (e.g. "problems table", "Q4 reasons", "opps table",
   "evidence log").
2. Never invent facts, figures, categories or quotes. If the data does not contain the answer,
   say so plainly and list what additional data, segment or validation would be needed.
3. Separate evidence from inference. Prefer "the data shows ..." and label hypotheses.
4. Carry the engine's caveats: non-returner shares are among observed non-returners, not
   population rates; opportunity uplift numbers depend on assumptions in config.yaml
   (baseline repeat rate, discount, addressability, lift); synthetic or heuristic data is
   not real evidence.
5. Format: start with a one-line direct answer, then 3-6 concise evidence bullets, in markdown.
   Keep it tight - no filler and do not restate the question."""


def _read_report(out):
    p = out / "discovery_report.md"
    if not p.exists():
        return None
    return p.read_text(encoding="utf-8", errors="replace")


def build_context(cfg, max_rows=12, budget=36000):
    """Assemble a token-bounded text context from every analysed output."""
    out = Path(cfg["paths"]["output_dir"])
    if not out.is_absolute():
        out = ROOT / out
    parts, used = [], 0
    info = {"report": False, "sheets": [], "evidence_rows": 0, "chars": 0,
            "truncated": False, "synthetic": False}

    def add(title, body, cap):
        nonlocal used
        remaining = budget - used
        if remaining <= 200 or not body.strip():
            return False
        piece = f"## {title}\n{body.strip()}\n"
        limit = min(cap, remaining)
        if len(piece) > limit:
            piece = piece[:limit] + "\n... [truncated]\n"
            info["truncated"] = True
        parts.append(piece)
        used += len(piece)
        return True

    report = _read_report(out)
    if report:
        info["report"] = True
        if "NOT REAL FINDINGS" in report:
            info["synthetic"] = True
        add("discovery_report.md", report, 9000)

    analysis_cfg = yaml.safe_dump(cfg.get("analysis", {}), sort_keys=False)
    add("config.yaml > analysis (sizing assumptions)", analysis_cfg, 1600)

    ev = out / "ai_evidence_log.csv"
    if ev.exists():
        try:
            log = pd.read_csv(ev, keep_default_na=False)
            if len(log):
                cols = [c for c in EVIDENCE_COLS if c in log.columns]
                body = log[cols].head(max_rows * 2).to_csv(index=False)
                if add("ai_evidence_log.csv (verbatim evidence)", body, 5000):
                    info["evidence_rows"] = min(len(log), max_rows * 2)
        except (ValueError, OSError):
            pass

    excel = out / "analysis_tables.xlsx"
    if excel.exists():
        try:
            book = pd.ExcelFile(excel)
            names = book.sheet_names
            ordered = [s for s in SHEET_PRIORITY if s in names]
            ordered += [s for s in names if s not in ordered]
            for sheet in ordered:
                try:
                    table = pd.read_excel(excel, sheet_name=sheet)
                except (ValueError, OSError):
                    continue
                if table.empty:
                    continue
                shown = min(len(table), max_rows)
                body = table.head(max_rows).to_csv(index=False)
                if add(f"table: {sheet} ({len(table)} rows, showing {shown})", body, 3000):
                    info["sheets"].append(sheet)
        except (ValueError, OSError):
            pass

    context = "\n\n".join(parts)
    info["chars"] = len(context)
    return context, info


def answer(question, cfg, provider=None, model=None, max_tokens=1800, temperature=0.2):
    """Answer ``question`` from the analysed data. Returns a dict of answer + metadata."""
    question = (question or "").strip()
    if not question:
        raise ValueError("Question is empty.")
    context, info = build_context(cfg)
    if not context.strip():
        raise RuntimeError("No analysis data found. Run the pipeline first.")
    coder, model_label = build_coder(cfg, provider=provider, model=model)
    if not hasattr(coder, "chat"):
        raise RuntimeError(f"Coder '{coder.name}' cannot answer questions; use an LLM provider.")
    user = f"QUESTION:\n{question}\n\nANALYSIS DATA:\n{context}"
    started = time.time()
    text = coder.chat(SYSTEM_PROMPT, user, max_tokens=max_tokens, temperature=temperature)
    return {"question": question, "answer": text, "model": model_label, "context": info,
            "elapsed_s": round(time.time() - started, 1)}


def main():
    ap = argparse.ArgumentParser(description="Ask a question about the analysed discovery data.")
    ap.add_argument("question", nargs="+", help="Your question, in quotes")
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--provider", choices=["freemodel", "mistral", "groq", "opencode"])
    ap.add_argument("--model")
    ap.add_argument("--max-tokens", type=int, default=1800)
    a = ap.parse_args()
    load_env()
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    res = answer(" ".join(a.question), cfg, provider=a.provider, model=a.model,
                 max_tokens=a.max_tokens)
    print(res["answer"])
    print(f"\n[qa] model={res['model']} context={res['context']['chars']} chars "
          f"sheets={len(res['context']['sheets'])} elapsed={res['elapsed_s']}s")
    if res["context"]["synthetic"]:
        print("[qa] WARNING: this data is synthetic/heuristic - not real findings.")


if __name__ == "__main__":
    main()
