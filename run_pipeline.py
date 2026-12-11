"""One command for the whole engine.

  python run_pipeline.py --demo                 # offline smoke test on SYNTHETIC data (not real findings)
  python run_pipeline.py                        # collect -> clean -> AI-code -> analyse -> report
  python run_pipeline.py --skip-collect         # reuse data/raw
  python run_pipeline.py --heuristic            # keyword coder instead of the AI model (testing only)

Coding provider defaults to coding.provider in config.yaml ("freemodel").
Override with --provider opencode|freemodel and --model <model-id>.
"""
import argparse
import shutil
from pathlib import Path

import yaml

from engine.env import load_env
from engine import analyze, clean, coder, collect, report

load_env()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--heuristic", action="store_true")
    ap.add_argument("--skip-collect", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--provider", choices=["freemodel", "opencode"])
    ap.add_argument("--model")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    d = Path(cfg["paths"]["data_dir"])
    if a.demo:
        from demo.make_demo_data import build
        for sub in ("raw", "processed", "coded", "meta", "validation"):
            shutil.rmtree(d / sub, ignore_errors=True)
            (d / sub).mkdir(parents=True, exist_ok=True)
        build(d)
        a.heuristic = True
    elif not a.skip_collect:
        collect.run(cfg)
    clean.run(cfg)
    coder.run(cfg, heuristic=a.heuristic, limit=a.limit, provider=a.provider, model=a.model)
    report.run(cfg)


if __name__ == "__main__":
    main()
