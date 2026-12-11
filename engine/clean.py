"""Stage 2 - CLEAN: merge, dedupe, scrub PII, drop spam, relevance pre-filter, language hint."""
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL = re.compile(r"https?://\S+")
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
UC_TERMS = re.compile(r"urban ?company|urban ?clap|\buc\b|अर्बन", re.I)
SERVICE_TERMS = re.compile(
    r"\b(ac|a\.c\.|air.?con|plumb|electrician|deep clean|home clean|bathroom|kitchen clean|sofa|"
    r"salon|parlou?r|facial|wax|massage|spa|pest|cockroach|termite|painter|painting|carpenter|"
    r"maid|housekeep|home service|geyser|washing machine|ro service|water purifier|"
    r"handyman|repair|service(?:man)? at home)\b", re.I)
SPAM = re.compile(r"(whatsapp me|dm me for|click here|earn \$|crypto|loan offer|telegram|"
                  r"subscribe to my|check my channel|promo code)", re.I)


def normalise(t):
    t = unicodedata.normalize("NFKC", str(t))
    t = URL.sub("[URL]", t)
    t = PHONE.sub("[PHONE]", t)
    t = EMAIL.sub("[EMAIL]", t)
    return re.sub(r"\s+", " ", t).strip()


def run(cfg):
    d = Path(cfg["paths"]["data_dir"])
    frames = [pd.read_csv(f, keep_default_na=False) for f in sorted((d / "raw").glob("*.csv"))]
    if not frames:
        raise SystemExit("No raw data found in data/raw. Run collect first (or use --demo).")
    df = pd.concat(frames, ignore_index=True)
    log = {"raw_rows": len(df)}
    df["text"] = df["text"].map(normalise)
    df["parent_context"] = df["parent_context"].map(normalise)
    c = cfg.get("clean", {})

    def drop(mask, why):
        nonlocal df
        log[why] = int(mask.sum())
        df = df[~mask]

    drop(df["text"].str.split().str.len().fillna(0) < c.get("min_words", 4), "dropped_too_short")
    key = df["text"].str.lower().str.replace(r"\W+", " ", regex=True).str.strip()
    drop(key.duplicated(), "dropped_duplicates")
    drop(df["text"].map(lambda t: bool(SPAM.search(t))), "dropped_spam")

    blob = df["text"] + " " + df["parent_context"] + " " + df["title"]
    df["mentions_uc"] = blob.map(lambda t: bool(UC_TERMS.search(t)))
    df["mentions_service"] = blob.map(lambda t: bool(SERVICE_TERMS.search(t)))
    is_store = df["source"].isin(["play_store", "app_store"])
    keep = is_store | df["mentions_uc"] | df["mentions_service"]
    drop(~keep, "dropped_off_topic_prefilter")

    df["script_hint"] = df["text"].map(
        lambda t: "devanagari" if len(DEVANAGARI.findall(t)) > 0.3 * max(len(t), 1) else
        ("mixed" if DEVANAGARI.search(t) else "latin"))
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    log["final_rows"] = len(df)
    log["by_source"] = df["source"].value_counts().to_dict()
    out = d / "processed"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "clean.csv", index=False)
    (out / "clean_report.json").write_text(json.dumps(log, indent=2))
    print("[clean]", log)
    return df
