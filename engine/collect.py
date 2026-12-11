"""Stage 1 - COLLECT public text into one unified table (data/raw/*.csv).

Only sources you are permitted to access:
  play_store     google-play-scraper (public store reviews), rating-STRATIFIED to fight negativity bias
  app_store      Apple's public customer-reviews RSS feed
  youtube        official YouTube Data API v3 (needs API key)
  manual_import  CSVs you export yourself from Trustpilot, complaint forums, X/Instagram/Facebook
                 searches, Quora, blogs, news comments ... (respect each site's terms; no logged-in
                 Urban Company pages, no app scraping)

Authors are one-way hashed; usernames are never stored.
"""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

from .env import load_env

COLS = ["post_id", "source", "source_detail", "author_hash", "date", "rating", "title",
        "text", "parent_context", "url", "likes", "is_synthetic"]


def _h(s):
    return hashlib.sha256(str(s).encode()).hexdigest()[:12]


def make_post(source, detail, author, date, text, rating=None, title="", parent="",
              url="", likes=None, synthetic=False):
    text = (text or "").strip()
    return dict(
        post_id=_h(f"{source}|{author}|{date}|{text[:100]}"), source=source,
        source_detail=detail, author_hash=_h("a|" + str(author)), date=str(date)[:10],
        rating=rating, title=title or "", text=text, parent_context=parent or "",
        url=url or "", likes=likes, is_synthetic=synthetic)


def _save(rows, name, raw_dir):
    df = pd.DataFrame(rows, columns=COLS)
    df.to_csv(Path(raw_dir) / f"{name}.csv", index=False)
    print(f"[collect] {name}: {len(df)} posts")
    return df


# ------------------------------------------------------------------ Play Store
def collect_play_store(cfg, raw_dir, meta_dir):
    from google_play_scraper import Sort, app, reviews
    rows = []
    for a in cfg["apps"]:
        hist = None
        try:
            info = app(a["app_id"], lang="en", country=a.get("country", "in"))
            hist = {str(i + 1): n for i, n in enumerate(info["histogram"])}
            Path(meta_dir, f"rating_histogram_{a['app_id']}.json").write_text(json.dumps(
                {"app_id": a["app_id"], "histogram": hist, "score": info.get("score"),
                 "ratings": info.get("ratings")}, indent=2))
            Path(meta_dir, "rating_histogram.json").write_text(json.dumps(hist))
        except Exception as e:  # noqa
            print("[play_store] could not read histogram:", e)
        for lang in a.get("langs", ["en", "hi"]):
            for star in (1, 2, 3, 4, 5):  # stratify by star so negatives do not dominate
                try:
                    res, _ = reviews(a["app_id"], lang=lang, country=a.get("country", "in"),
                                     sort=Sort.NEWEST, count=a.get("per_star", 300),
                                     filter_score_with=star)
                except Exception as e:  # noqa
                    print(f"[play_store] {lang} {star}* failed: {e}")
                    continue
                for r in res:
                    rows.append(make_post(
                        "play_store", a["app_id"], r["reviewId"], r["at"], r["content"],
                        rating=r["score"], likes=r.get("thumbsUpCount"),
                        url=f"https://play.google.com/store/apps/details?id={a['app_id']}"))
                time.sleep(1)
    return _save(rows, "play_store", raw_dir)


# ------------------------------------------------------------------ App Store
def collect_app_store(cfg, raw_dir):
    rows = []
    for p in range(1, cfg.get("pages", 10) + 1):
        url = (f"https://itunes.apple.com/{cfg.get('country', 'in')}/rss/customerreviews/"
               f"page={p}/id={cfg['app_id']}/sortby=mostrecent/json")
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "research-bot/1.0"})
            entries = r.json().get("feed", {}).get("entry", [])
        except Exception as e:  # noqa
            print("[app_store] page", p, "failed:", e)
            break
        if not entries:
            break
        for e in entries:
            if "im:rating" not in e:
                continue
            rows.append(make_post(
                "app_store", cfg["app_id"], e["id"]["label"], e["updated"]["label"],
                e["content"]["label"], rating=int(e["im:rating"]["label"]),
                title=e["title"]["label"]))
        time.sleep(1)
    return _save(rows, "app_store", raw_dir)


# ------------------------------------------------------------------ YouTube
def collect_youtube(cfg, raw_dir):
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    yt = build("youtube", "v3", developerKey=os.environ["YOUTUBE_API_KEY"])
    rows = []
    for q in cfg["queries"]:
        vids = yt.search().list(q=q, part="snippet", type="video", regionCode="IN",
                                maxResults=cfg.get("videos_per_query", 8)).execute()["items"]
        for v in vids:
            vid, title = v["id"]["videoId"], v["snippet"]["title"]
            token, got = None, 0
            while got < cfg.get("comments_per_video", 150):
                try:
                    resp = yt.commentThreads().list(part="snippet", videoId=vid, maxResults=100,
                                                    textFormat="plainText", pageToken=token).execute()
                except HttpError:
                    break  # comments disabled
                for it in resp["items"]:
                    c = it["snippet"]["topLevelComment"]["snippet"]
                    rows.append(make_post("youtube", f"video:{vid}", it["id"], c["publishedAt"],
                                          c["textDisplay"], parent=title,
                                          url=f"https://youtube.com/watch?v={vid}", likes=c.get("likeCount")))
                    got += 1
                token = resp.get("nextPageToken")
                if not token:
                    break
    return _save(rows, "youtube", raw_dir)


# ------------------------------------------------------------------ Manual import
def collect_manual(cfg, raw_dir, name="manual_import"):
    """CSV columns: source, source_detail, author, date, rating, title, text, parent_context, url.
    Use for Trustpilot, consumer-complaint forums, X/Instagram/Facebook, Quora, blogs, news."""
    rows = []
    base = Path(cfg.get("dir", "data/manual_import"))
    recursive = bool(cfg.get("recursive", True))
    if base.exists():
        files = sorted(base.rglob("*.csv") if recursive else base.glob("*.csv"))
    else:
        files = []
    for f in files:
        if f.name.startswith("_"):
            continue
        df = pd.read_csv(f, keep_default_na=False)
        for i, r in df.iterrows():
            rows.append(make_post(r.get("source") or name, r.get("source_detail", ""),
                                  r.get("author") or f"{f.stem}-{i}", r.get("date", ""),
                                  r.get("text", ""), rating=(r.get("rating") or None),
                                  title=r.get("title", ""), parent=r.get("parent_context", ""),
                                  url=r.get("url", "")))
    return _save(rows, name, raw_dir)


def run(cfg, only=None):
    load_env()
    d = Path(cfg["paths"]["data_dir"])
    raw, meta = d / "raw", d / "meta"
    raw.mkdir(parents=True, exist_ok=True)
    meta.mkdir(parents=True, exist_ok=True)
    s = cfg["sources"]
    jobs = {
        "play_store": lambda: collect_play_store(s["play_store"], raw, meta),
        "app_store": lambda: collect_app_store(s["app_store"], raw),
        "youtube": lambda: collect_youtube(s["youtube"], raw),
        "trustpilot": lambda: collect_manual(s.get("trustpilot", {}), raw, "trustpilot"),
        "consumer_complaints": lambda: collect_manual(s.get("consumer_complaints", {}), raw, "consumer_complaints"),
        "manual_import": lambda: collect_manual(s.get("manual_import", {}), raw, "manual_import"),
    }
    for name, fn in jobs.items():
        if only and name != only:
            continue
        scfg = s.get(name, {})
        if not isinstance(scfg, dict) or (not scfg.get("enabled", False) and not only):
            continue
        try:
            fn()
        except KeyError as e:
            print(f"[collect] {name} skipped - missing credential/config {e}")
        except Exception as e:  # noqa
            print(f"[collect] {name} FAILED: {e}")


if __name__ == "__main__":
    import yaml
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--source")
    a = ap.parse_args()
    run(yaml.safe_load(open(a.config)), a.source)
