# Urban Company Repeat-Booking Discovery Engine

Collect -> Clean -> AI-Code -> Quantify/De-bias -> Validate -> Report, with an auto-generated **AI Evidence Log**.

## Quick start
```bash
pip install -r requirements.txt
copy .env.example .env             # then put keys in .env (never commit .env)
python run_pipeline.py --demo        # offline smoke test on SYNTHETIC data (proves it runs; NOT findings)

python run_pipeline.py --limit 300   # PILOT: code 300 posts first, check quotes, refine engine/schema.py
python run_pipeline.py --skip-collect  # full run on everything collected
```
AI coding defaults to the FreeModel API (`coding.provider: freemodel`) using `Free_Model_API_Key` (or `FREEMODEL_API_KEY`) from `.env`. The default free model is `gpt-6-luna`; if it is overloaded or unavailable, the coder automatically falls back to the other free models listed in `coding.freemodel.fallback_models`. FreeModel free tokens require a one-time Telegram verification in the FreeModel dashboard. Other supported providers: `opencode` (local CLI), `groq` (Groq OpenAI-compatible API, `GROQ_API_KEY` / `Groq_API_Key`) and `mistral` (`MISTRAL_API_KEY` / `Misral_API_Key`). Override at run time with `--provider` / `--model`; each provider caches separately and can be consolidated with `engine.coder.consolidate(cfg)`. Only `YOUTUBE_API_KEY` and one LLM key are required; `.env` is gitignored.
Outputs (in `outputs/`): `discovery_report.md` (answers Q1-Q8), `analysis_tables.xlsx`,
`ai_evidence_log.csv`, `coded_posts_full.csv`.

## Ask a question about the analysis
After a run, open the **Ask** tab in Streamlit (`streamlit run streamlit_app.py`), type any
question and the engine answers it using only the analysed outputs (report, every analysis
table, the AI evidence log and the config assumptions). It cites the numbers/quotes it used
and says so when the data cannot answer. The same works from the CLI:
```bash
python -m engine.qa "Why do customers in Bangalore stop rebooking?"
```

## Sources
| Source | How | Notes |
|---|---|---|
| Play Store | `google-play-scraper`, stratified 1-5 star | also saves true star histogram -> used to re-weight |
| App Store | Apple public reviews RSS | set `app_id`/`country` to the App Store listing you want |
| YouTube | official Data API | comments on UC / home-cleaning videos |
| Trustpilot | **manual CSV** (`data/manual_import/trustpilot/`) | export/copy public reviews yourself within site terms |
| Consumer complaint forums | **manual CSV** (`data/manual_import/consumer_complaints/`) | e.g. ConsumerComplaints.in; export/copy yourself within site terms |
| Other public sources | **manual CSV** (`data/manual_import/`) | X/Instagram/Facebook, Quora, blogs etc.; export/copy yourself, no logged-in/app scraping |

Authors are hashed; phone numbers/emails are scrubbed. Keep raw data private.

## How the 8 questions are answered
| Question | Codebook fields | Report section |
|---|---|---|
| Q1 expectations after completion | `expectations` | Q1 |
| Q2 how/when a need arises | `need_triggers`, `recurrence_interval` | Q2 |
| Q3 who/what next | `turn_to`, `next_need_type` | Q3 |
| Q4 why they did/didn't rebook | `reasons_return/not_return`, `own_words_reason`, verbatim `quote` | Q4 |
| Q5 outside the app | `turn_to`, `offapp_direct_pro_contact` | Q5 |
| Q6 returners vs non-returners | `return_status` x all features, Fisher tests | Q6 |
| Q7 by category/city/household/channel | segment tables, min cell size | Q7 |
| Q8 unmet needs | `unmet_need` -> TF-IDF/KMeans clusters | Q8 |

## Bias handling
- **Negativity bias:** Play Store re-weighting to the true star histogram; 1 author = 1 vote per theme; Wilson CIs; `robust` flag; neutral/positive need-side threads included.
- **Silent non-returners:** need-side analysis (is UC named when people ask who to call?), explicit vs implied evidence, opportunity sizing discounted, thin themes labelled *hypothesis*. Close the gap with 10-15 short interviews/survey of lapsed customers.

## Validation (do this before submitting)
```bash
python -m engine.validate sample --n 100        # blind sheet -> hand-label human_* columns
python -m engine.validate score                 # accuracy, Cohen's kappa, multilabel F1
python run_pipeline.py --provider freemodel --model <other-free-model>, copy coded.csv,
python -m engine.validate model-agreement --other <second_model_coded.csv>
```
Re-run `run_pipeline.py --skip-collect` afterwards: validation results flow into the evidence log.
Quotes not found verbatim in the post are auto-discarded (hallucination tripwire).

## Things YOU must set
`config.yaml > analysis`: `baseline_repeat_rate` (placeholder!), addressability, lift, effort are **assumptions**.
Pricing-related findings are recorded but sized at 0 (out of scope for solutions).
