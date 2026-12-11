"""Stage 3 - CODE every post against the codebook.

coder=freemodel  FreeModel.in OpenAI-compatible API using FREEMODEL_API_KEY / Free_Model_API_Key.
                 Falls back across coding.freemodel.fallback_models when a model is overloaded.
coder=groq       Groq OpenAI-compatible API using GROQ_API_KEY / Groq_API_Key (fallback when FreeModel runs out).
coder=mistral    Mistral OpenAI-compatible API using MISTRAL_API_KEY / Misral_API_Key.
coder=llm        Local OpenCode CLI (`opencode run`) with structured JSON, cached on (post, prompt hash, model).
coder=heuristic  Keyword rules. ONLY for offline testing / demo - NOT valid evidence.

Caches are per provider/model. `consolidate(cfg)` rebuilds coded.csv from all prompt-matching
caches (FreeModel preferred, then Groq/Mistral/OpenCode) so a run can resume across providers.

Guards: enum clipping, and the verbatim-quote check (a quote that is not a real substring of the
post is discarded and flagged quote_verified=False - our hallucination tripwire).
"""
import json
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm

from . import schema as S
from .env import free_model_key, groq_key, load_env, mistral_key


def _opencode_cmd():
    found = shutil.which("opencode")
    if found:
        shim = Path(found)
        if shim.suffix.lower() == ".ps1":
            exe = shim.parent / "node_modules" / "opencode-ai" / "bin" / "opencode.exe"
            if exe.exists():
                return [str(exe)]
        return [found]
    raise RuntimeError("opencode CLI not found on PATH")


def _norm(s):
    return " ".join(str(s).split()).lower().strip(" \"'“”‘’")


RETRY_HINT = re.compile(r"try again in ([\d.]+)s", re.I)


def _retry_delay(err, attempt):
    delay = 2 ** attempt
    headers = getattr(getattr(err, "response", None), "headers", {}) or {}
    for key in ("retry-after", "x-ratelimit-reset-tokens", "x-ratelimit-reset-requests"):
        value = headers.get(key)
        if value:
            try:
                delay = max(delay, float(str(value).rstrip("s")) + 1)
            except ValueError:
                pass
    hint = RETRY_HINT.search(str(err))
    if hint:
        delay = max(delay, float(hint.group(1)) + 1)
    return min(delay, 90)


# ------------------------------------------------------------------ sanitise
def sanitise(rec, text):
    out = {}
    for b in S.BOOL_FIELDS:
        out[b] = bool(rec.get(b, False))
    for f, vals in S.ENUM_FIELDS.items():
        v = rec.get(f)
        out[f] = v if v in vals else ("unknown" if "unknown" in vals else vals[-1])
    for f, d in S.LIST_FIELDS.items():
        v = [x for x in (rec.get(f) or []) if x in d]
        out[f] = "|".join(dict.fromkeys(v))
    for t in S.TEXT_FIELDS:
        out[t] = str(rec.get(t, "") or "").strip()
    try:
        out["confidence"] = max(0.0, min(1.0, float(rec.get("confidence", 0.5))))
    except (TypeError, ValueError):
        out["confidence"] = 0.5
    q = _norm(out["quote"])
    out["quote_verified"] = bool(q) and q in _norm(text)
    if out["quote"] and not out["quote_verified"]:
        out["quote"] = ""  # never surface an unverified quote
    return out


# ------------------------------------------------------------------ LLM coder
def _output_text(stdout):
    text = ""
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        if event.get("type") == "text":
            text += (event.get("part") or {}).get("text", "")
    return text.strip()


def _extract_json(text):
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end <= start:
        start, end = text.find("{"), text.rfind("}")
    raw = text[start:end + 1]
    try:
        return json.loads(raw)
    except ValueError:
        raw = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', raw)
        raw = re.sub(r"\bTrue\b", "true", raw)
        raw = re.sub(r"\bFalse\b", "false", raw)
        raw = re.sub(r"\bNone\b", "null", raw)
        return json.loads(raw)


class LLMCoder:
    name = "llm"

    def __init__(self, model, batch_size=12, timeout=900):
        load_env()
        self.model = model
        self.batch_size = max(1, int(batch_size))
        self.timeout = int(timeout)
        self.cmd = _opencode_cmd()

    def _prompt(self, rows):
        posts = []
        for r in rows:
            rating = str(r.get("rating", ""))
            posts.append({
                "post_id": str(r["post_id"]),
                "source": str(r["source"]),
                "source_detail": str(r["source_detail"]),
                "rating": "" if rating in ("", "nan", "None") else rating,
                "parent_context": str(r.get("parent_context", ""))[:800],
                "text": str(r["text"])[:3500],
            })
        return S.SYSTEM_PROMPT + "\n\nPOSTS:\n" + json.dumps(posts, ensure_ascii=False)

    def code(self, rows):
        prompt = self._prompt(rows)
        cmd = self.cmd + ["run", "--model", self.model, "--format", "json"]
        err = RuntimeError("no coding output")
        for attempt in range(6):
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=self.timeout)
                if p.returncode:
                    raise RuntimeError(f"opencode exit {p.returncode}: {p.stderr[-600:]}")
                raw = _extract_json(_output_text(p.stdout))
                if isinstance(raw, dict):
                    raw = [raw]
                recs = {str(x["post_id"]): x for x in raw
                        if isinstance(x, dict) and "post_id" in x}
                if len(recs) != len(rows):
                    raise RuntimeError(f"expected {len(rows)} codings, got {len(recs)}")
                return recs
            except Exception as e:
                err = e
            time.sleep(_retry_delay(err, attempt))
        raise RuntimeError(f"coding failed: {err}")

    def chat(self, system, user, max_tokens=2000, temperature=0.2):
        """Free-form completion (used by the 'Ask a question' feature)."""
        prompt = system.rstrip() + "\n\n" + user.strip()
        cmd = self.cmd + ["run", "--model", self.model, "--format", "json"]
        err = RuntimeError("no chat output")
        for attempt in range(4):
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=self.timeout)
                if p.returncode:
                    raise RuntimeError(f"opencode exit {p.returncode}: {p.stderr[-600:]}")
                text = _output_text(p.stdout).strip()
                if not text:
                    raise RuntimeError("empty chat output")
                return text
            except Exception as e:
                err = e
            time.sleep(_retry_delay(err, attempt))
        raise RuntimeError(f"chat failed: {err}")


class APICoder:
    name = "freemodel"

    def __init__(self, model, base_url="https://freemodel.in/v1", timeout=900, batch_size=12,
                 fallback_models=None, api_key=None, label="freemodel"):
        load_env()
        self.name = label
        self.label = label
        self.model = model
        self.models = [model] + [m for m in (fallback_models or []) if m and m != model]
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.timeout = int(timeout)
        self.batch_size = max(1, int(batch_size))
        self.key = api_key
        if not self.key and label == "freemodel":
            self.key = free_model_key()
        if not self.key:
            raise RuntimeError(f"{label} API key missing from .env")

    def _posts(self, rows):
        posts = []
        for r in rows:
            rating = str(r.get("rating", ""))
            posts.append({
                "post_id": str(r["post_id"]),
                "source": str(r["source"]),
                "source_detail": str(r["source_detail"]),
                "rating": "" if rating in ("", "nan", "None") else rating,
                "parent_context": str(r.get("parent_context", ""))[:800],
                "text": str(r["text"])[:3500],
            })
        return posts

    def code(self, rows):
        payload = {
            "messages": [
                {"role": "system", "content": S.SYSTEM_PROMPT},
                {"role": "user", "content": "POSTS:\n" + json.dumps(self._posts(rows), ensure_ascii=False)},
            ],
            "temperature": 0,
            "max_tokens": min(16000, max(1024, len(rows) * 400)),
        }
        headers = {"Authorization": "Bearer " + self.key, "Content-Type": "application/json"}
        err = RuntimeError("no coding output")
        for model in self.models:
            payload["model"] = model
            if self.label == "groq" and "gpt-oss" in model:
                payload["reasoning_effort"] = "low"
            else:
                payload.pop("reasoning_effort", None)
            for attempt in range(3):
                try:
                    p = requests.post(self.url, headers=headers, json=payload,
                                      timeout=(15, self.timeout))
                    if p.status_code >= 400:
                        try:
                            detail = p.json().get("error", {})
                            msg = detail.get("message") or str(detail)
                        except ValueError:
                            msg = p.text[:300]
                        err = RuntimeError(f"{self.label}[{model}] HTTP {p.status_code}: {msg}")
                        # Rate limits, overload and server faults are worth retrying; a bad key,
                        # a paid-only model (403) or an unknown model (404) means switch model.
                        if not (p.status_code == 429 or p.status_code >= 500):
                            break
                    else:
                        body = p.json()
                        raw = _extract_json(body["choices"][0]["message"]["content"])
                        if isinstance(raw, dict):
                            raw = [raw]
                        recs = {str(x["post_id"]): x for x in raw
                                if isinstance(x, dict) and "post_id" in x}
                        if len(recs) != len(rows):
                            raise RuntimeError(
                                f"{self.label}[{model}] expected {len(rows)} codings, got {len(recs)}")
                        for rec in recs.values():
                            rec["_model"] = model
                        return recs
                except Exception as e:
                    err = e
                time.sleep(_retry_delay(err, attempt))
        raise RuntimeError(f"coding failed after trying {', '.join(self.models)}: {err}")

    def chat(self, system, user, max_tokens=2000, temperature=0.2):
        """Free-form completion (used by the 'Ask a question' feature)."""
        base = {
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {"Authorization": "Bearer " + self.key, "Content-Type": "application/json"}
        err = RuntimeError("no chat output")
        for model in self.models:
            payload = dict(base, model=model)
            if self.label == "groq" and "gpt-oss" in model:
                payload["reasoning_effort"] = "low"
            for attempt in range(3):
                try:
                    p = requests.post(self.url, headers=headers, json=payload,
                                      timeout=(15, self.timeout))
                    if p.status_code >= 400:
                        try:
                            detail = p.json().get("error", {})
                            msg = detail.get("message") or str(detail)
                        except ValueError:
                            msg = p.text[:300]
                        err = RuntimeError(f"{self.label}[{model}] HTTP {p.status_code}: {msg}")
                        if not (p.status_code == 429 or p.status_code >= 500):
                            break
                    else:
                        body = p.json()
                        text = (body["choices"][0]["message"]["content"] or "").strip()
                        if not text:
                            raise RuntimeError(f"{self.label}[{model}] empty chat output")
                        return text
                except Exception as e:
                    err = e
                time.sleep(_retry_delay(err, attempt))
        raise RuntimeError(f"chat failed after trying {', '.join(self.models)}: {err}")


# ------------------------------------------------------------------ heuristic coder
def _any(rules, t):
    return [c for c, p in rules.items() if re.search(p, t)]


CAT = {"ac_repair_service": r"\bac\b|air.?con|split ac|ac service",
       "deep_home_cleaning": r"deep clean|home clean|sofa|full home|carpet",
       "bathroom_kitchen_cleaning": r"bathroom clean|kitchen clean",
       "plumber": r"plumb|\btap\b|leak", "electrician": r"electrician|\bfan\b|wiring",
       "carpenter": r"carpent", "salon_women": r"facial|waxing|manicure|pedicure|threading|salon",
       "salon_men": r"men'?s (salon|grooming)|beard|haircut",
       "massage_spa": r"massage|\bspa\b", "pest_control": r"pest|cockroach|termite",
       "painting": r"paint", "water_purifier": r"\bro\b|water purifier",
       "appliance_repair": r"washing machine|fridge|geyser",
       "instahelp_quick_housekeeping": r"instahelp|quick maid|insta ?help"}
CITIES = ["bangalore", "bengaluru", "mumbai", "delhi", "gurgaon", "gurugram", "noida", "pune",
          "hyderabad", "chennai", "kolkata", "ahmedabad", "jaipur", "lucknow", "meerut", "chandigarh"]
HOUSE = {"pg_hostel": r"\bpg\b|hostel", "elderly_household": r"elderly|my parents|old parents",
         "couple_or_family": r"my family|kids|children|wife|husband|joint family",
         "single_professional": r"live alone|living alone|bachelor|single", "renter": r"landlord|tenant|rented|rent\b",
         "homeowner": r"my own (flat|house)|i own"}
CHAN = {"friend_family_referral": r"friend (told|recommended|suggested)|referred|colleague (told|recommended)",
        "society_or_neighbour": r"neighbou?r (told|recommended)|society (group|whatsapp)",
        "social_media_or_ad": r"saw (an )?ad|instagram|influencer|youtube ad",
        "google_search": r"googled|google search|searched on google"}
EXPECT = {"followup_check": r"follow.?up|check.?in|called to ask|nobody called|no call after",
          "warranty_clarity": r"warranty|guarantee|redo|re-do",
          "same_pro_rebook": r"same (pro|professional|guy|person|girl|technician)|rebook (him|her)|favou?rite (pro|professional)",
          "proof_of_work": r"invoice|bill|report|photos?|explain(ed)? what",
          "clean_after": r"left (a )?mess|mess after|clean(ed)? up after|dirty after",
          "next_service_reminder": r"remind|reminder|when (the )?next service|due for service",
          "issue_resolution": r"resolve|resolution|refund|complaint|support (kept|took|was)",
          "aftercare_advice": r"tips|aftercare|advice on how"}
NEED = {"breakdown_or_failure": r"stopped working|broke|broken|not cooling|leaking|leak|fault|breakdown",
        "seasonal_prep": r"summer|monsoon|before season|season",
        "periodic_schedule": r"every (month|year|six months|6 months|summer)|yearly|annual|routine",
        "event_or_guests": r"guests|diwali|festival|wedding|party",
        "move_in_out": r"moved|moving|new flat|shifting|handover",
        "visible_dirt_or_wear": r"dirty|dusty|smell|stain",
        "pests_or_health": r"cockroach|pest|allerg",
        "grooming_occasion": r"occasion|function|facial before",
        "recommended_by_others": r"recommend|suggested"}
TURN = {"urban_company_app": r"book(ed)? (it )?(on|via|through) (uc|urban)|open(ed)? (the )?(uc|urban company)",
        "previous_pro_direct": r"(his|her) (number|direct)|call(ed)? (him|her) directly|same (guy|pro|person) directly|gave me (his|her) number",
        "local_provider": r"local (guy|mechanic|plumber|electrician|parlou?r|provider|technician)|my own (ac|plumber|guy)|call my (local|own)",
        "neighbour_or_friend": r"neighbou?r|friend",
        "family": r"my (mom|mother|dad|father|brother|sister|wife|husband)",
        "whatsapp_or_society_group": r"whatsapp|society group|rwa|facebook group",
        "google_search_or_maps": r"google|justdial|sulekha|maps",
        "other_platform": r"housejoy|another app|other app|competitor|snabbit|pronto",
        "diy": r"myself|diy|youtube tutorial"}
NOTRET = {"no_new_need_yet": r"no need yet|didn'?t need|haven'?t needed|no new need|works fine",
          "forgot_uc_or_no_prompt": r"forgot|no reminder|nothing (after|prompted)|never reminded",
          "unaware_other_categories": r"didn'?t know (they|uc|urban company)|did not know (they|uc)|only (for|does)",
          "wanted_same_pro_unavailable": r"same (pro|professional|person|guy|girl).{0,40}(not|can'?t|couldn'?t|unavailable)|every time a different",
          "quality_or_redo_hassle": r"redo|re-do|poor (job|work)|bad (job|work)|not satisfied|damaged|warranty claim",
          "support_or_refund_experience": r"support (kept|took|was)|refund|customer care|no response",
          "price_perceived_higher": r"expensive|costly|prices? (went|are|is)|cheaper (locally|outside)|overpriced",
          "local_provider_default": r"local (guy|mechanic|plumber|provider|parlou?r)|my own (guy|plumber|ac)|neighbou?r'?s? (guy|own)|trusted (local|guy)",
          "pro_direct_contact_offapp": r"gave me (his|her) number|call(ed)? (him|her) directly|directly now",
          "booking_friction_or_slots": r"no slots?|slot|cancel|resched|too many steps",
          "trust_or_safety_concern": r"unsafe|safety|stranger|theft|privacy",
          "app_ux_or_bug": r"\bbug\b|crash|login|payment failed|app (is )?(slow|hang)",
          "moved_or_context_change": r"moved (to|cities)|shifted to"}
RET = {"good_quality": r"quality|great job|excellent|well done|perfect",
       "trust_or_safety": r"verified|trust|safe",
       "convenience_or_ease": r"easy|hassle.?free|on time|convenient",
       "same_pro_available": r"same (pro|professional|person|guy|girl) (came|again|was)",
       "range_of_services": r"salon and|cleaning and|different services|many services",
       "reliable_support": r"support (fixed|resolved|helped)|resolved (quickly|my)",
       "habit_or_routine": r"every (month|year|summer)|regular|routine"}
NOT_RET_STATUS = r"never (booked|used|ordered) (again|them again)|didn'?t book again|haven'?t (used|booked).{0,20}(again|since)|stopped using|uninstalled|one.?time|call my (local|own)|now i (use|call)|forgot (uc|urban)"
RET_STATUS = r"booked again|rebooked|second time|every (month|year|summer)|use (them|uc|urban company) regularly|always book|repeat customer|again and again"
UNMET = [(r"save (my )?(favou?rite|same) (pro|professional)|rebook (the )?same", "Save and rebook a favourite professional easily"),
         (r"(yearly|annual|periodic|maintenance) (reminder|schedule|plan)|remind me when", "Proactive reminders when the next service is due"),
         (r"all (my )?(past )?(jobs|bookings|warranty)|warranty (in one place|tracker)", "One place to see past jobs, invoices and warranty status"),
         (r"follow.?up (call|message)|check.?in (after|call)", "Post-service follow-up to confirm the job is OK"),
         (r"bundle|do both (together|in one)|combine (services|bookings)", "Book several services together in one visit/slot"),
         (r"know what else|suggest(ion)? (for|of) other services|didn'?t know.*(offer|do)", "Discover what other services are offered")]


def _sentence(text, patterns):
    for s in re.split(r"(?<=[.!?\n])\s+", text):
        if any(re.search(p, s.lower()) for p in patterns):
            return " ".join(s.split()[:25])
    return " ".join(text.split()[:25])


class HeuristicCoder:
    name = "heuristic"

    def code(self, row):
        text = f"{row['title']} {row['text']}"
        t = text.lower()
        ctx = f"{t} {str(row['parent_context']).lower()}"
        uc = bool(re.search(r"urban ?company|urban ?clap|\buc\b", ctx))
        cat = (_any(CAT, ctx) or ["unknown"])[0]
        city = next((c.title() for c in CITIES if c in ctx), "")
        status = "not_returned" if re.search(NOT_RET_STATUS, t) else \
            "returned" if re.search(RET_STATUS, t) else ("ambiguous" if uc else "not_applicable")
        rec_req = bool(re.search(r"who (do|should) (you|i)|recommend|suggest(ion)?s? for|any good|reliable", str(row["parent_context"]).lower() + " " + t[:120])) and "?" in text[:300]
        nr = _any(NOTRET, t) if status != "returned" else []
        rr = _any(RET, t) if status == "returned" else []
        pats = [NOTRET.get(x) for x in nr] + [RET.get(x) for x in rr] or [NOT_RET_STATUS]
        unmet = next((u for p, u in UNMET if re.search(p, t)), "")
        h = {"relevant": uc or cat != "unknown" or rec_req, "is_urban_company": uc,
             "is_recommendation_request": rec_req, "uc_named_as_option": uc and rec_req,
             "offapp_direct_pro_contact": "pro_direct_contact_offapp" in nr or "previous_pro_direct" in _any(TURN, t),
             "category": cat, "city": city,
             "household_type": (_any(HOUSE, t) or ["unknown"])[0],
             "discovery_channel": (_any(CHAN, t) or ["unknown"])[0],
             "journey_stage": "churn_reflection" if status == "not_returned" else
             ("post_completion" if _any(EXPECT, t) else ("next_need" if rec_req else "other")),
             "return_status": status,
             "return_evidence": "explicit" if re.search(NOT_RET_STATUS + "|" + RET_STATUS, t) else ("implied" if nr else "none"),
             "return_evidence_quote": "",
             "expectations": _any(EXPECT, t) or ["nothing"],
             "need_triggers": _any(NEED, t) or ["none_stated"],
             "turn_to": _any(TURN, t) or ["unknown"],
             "reasons_not_return": nr[:3], "reasons_return": rr[:3],
             "next_need_type": "different_service" if re.search(r"different service|other service|didn'?t know (they|uc)", t) else "unspecified",
             "recurrence_interval": "yearly" if re.search(r"every (year|summer)|yearly|annual", t) else "unspecified",
             "unmet_need": unmet, "own_words_reason": _sentence(text, [p for p in pats if p]) if (nr or rr) else "",
             "quote": _sentence(text, [p for p in pats if p]), "english_gloss": "",
             "sentiment": "negative" if nr else ("positive" if rr else "neutral"), "confidence": 0.4}
        return h


# ------------------------------------------------------------------ runner
def build_coder(cfg, provider=None, model=None, heuristic=False):
    """Build the coding/chat backend from config plus CLI overrides.

    Returns ``(coder, model_label)`` where ``model_label`` is the provider/model
    string used in cache filenames, logs and the evidence log.
    """
    coding = cfg["coding"]
    provider = (provider or coding.get("provider", "freemodel")).lower()
    if heuristic:
        return HeuristicCoder(), "keyword-rules"
    if provider == "freemodel":
        api = coding.get("freemodel", {})
        api_model = model or api.get("model", "gpt-6-luna")
        if api_model.startswith("freemodel/"):
            api_model = api_model.split("/", 1)[1]
        coder = APICoder(
            api_model,
            base_url=api.get("base_url", "https://freemodel.in/v1"),
            timeout=coding.get("timeout", 900),
            batch_size=coding.get("batch_size", 12),
            fallback_models=api.get("fallback_models"),
        )
        return coder, f"freemodel/{api_model}"
    if provider == "mistral":
        api = coding.get("mistral", {})
        api_model = model or api.get("model", "mistral-large-latest")
        if api_model.startswith("mistral/"):
            api_model = api_model.split("/", 1)[1]
        coder = APICoder(
            api_model,
            base_url=api.get("base_url", "https://api.mistral.ai/v1"),
            timeout=coding.get("timeout", 300),
            batch_size=coding.get("batch_size", 12),
            fallback_models=api.get("fallback_models"),
            api_key=mistral_key(),
            label="mistral",
        )
        return coder, f"mistral/{api_model}"
    if provider == "groq":
        api = coding.get("groq", {})
        api_model = model or api.get("model", "llama-3.3-70b-versatile")
        if api_model.startswith("groq/"):
            api_model = api_model.split("/", 1)[1]
        coder = APICoder(
            api_model,
            base_url=api.get("base_url", "https://api.groq.com/openai/v1"),
            timeout=coding.get("timeout", 300),
            batch_size=coding.get("batch_size", 12),
            fallback_models=api.get("fallback_models"),
            api_key=groq_key(),
            label="groq",
        )
        return coder, f"groq/{api_model}"
    if provider == "opencode":
        api_model = model or cfg["model"]
        coder = LLMCoder(
            api_model,
            batch_size=coding.get("batch_size", 12),
            timeout=coding.get("timeout", 900),
        )
        return coder, api_model
    raise RuntimeError(f"unknown coding provider: {provider}")


def run(cfg, heuristic=False, model=None, out=None, ids_file=None, limit=None, provider=None):
    load_env()
    d = Path(cfg["paths"]["data_dir"])
    df = pd.read_csv(d / "processed" / "clean.csv", keep_default_na=False)
    if ids_file:
        ids = set(pd.read_csv(ids_file)["post_id"])
        df = df[df.post_id.isin(ids)]
    if limit:
        df = df.head(limit)
    coder, model = build_coder(cfg, provider=provider, model=model, heuristic=heuristic)
    cache_f = d / "coded" / f"cache_{coder.name}_{S.PROMPT_HASH}_{model.replace('/', '_')}.jsonl"
    cache = {}
    if cache_f.exists():
        with cache_f.open(encoding="utf-8") as fh:
            for line in fh:
                j = json.loads(line)
                cache[j["post_id"]] = j["rec"]
    todo = [r for _, r in df.iterrows() if r["post_id"] not in cache]
    print(f"[code] coder={coder.name} model={model} posts={len(df)} cached={len(df) - len(todo)} to_code={len(todo)}")

    if heuristic:
        batches = [[r] for r in todo]
    else:
        size = coder.batch_size
        batches = [todo[i:i + size] for i in range(0, len(todo), size)]

    def work(batch_rows):
        if heuristic:
            return {str(batch_rows[0]["post_id"]): coder.code(batch_rows[0])}
        return coder.code(batch_rows)

    failed = []
    with cache_f.open("a", encoding="utf-8") as fh, ThreadPoolExecutor(
            cfg["coding"].get("workers", 1) if not heuristic else 1) as ex:
        futures = {ex.submit(work, b): b for b in batches}
        for fut in tqdm(as_completed(futures), total=len(batches)):
            batch_rows = futures[fut]
            try:
                recs = fut.result()
            except Exception as e:  # keep successful batches cached; rerun resumes
                failed.append((batch_rows, e))
                print(f"[code] batch of {len(batch_rows)} failed: {e}")
                continue
            for r in batch_rows:
                pid = r["post_id"]
                rec = recs.get(str(pid))
                if rec is None:
                    failed.append(([r], RuntimeError(f"no coding returned for post_id={pid}")))
                    continue
                cache[pid] = rec
                fh.write(json.dumps({"post_id": pid, "rec": rec}, ensure_ascii=False) + "\n")
            fh.flush()
    if failed:
        missing = sum(len(b) for b, _ in failed)
        raise RuntimeError(f"{len(failed)} batch(es) failed, {missing} posts uncoded; rerun to resume")
    rows = []
    for _, r in df.iterrows():
        cached = cache[r["post_id"]]
        c = sanitise(cached, f"{r['title']} {r['text']}")
        if heuristic:
            model_label = "keyword-rules"
        elif cached.get("_model"):
            model_label = f"freemodel/{cached['_model']}"
        else:
            model_label = model
        c.update(post_id=r["post_id"], coder=coder.name, model=model_label,
                 prompt_hash=S.PROMPT_HASH)
        rows.append(c)
    outp = Path(out) if out else d / "coded" / "coded.csv"
    pd.DataFrame(rows).to_csv(outp, index=False)
    print(f"[code] wrote {outp}  (quotes verified: {sum(x['quote_verified'] for x in rows)}/{len(rows)})")


def consolidate(cfg):
    """Rebuild coded.csv from every cache that matches the current prompt hash.

    Freemodel codings are preferred; other coders fill the gaps. This lets a run be
    resumed across providers (e.g. when a free API quota runs out) without re-coding.
    """
    d = Path(cfg["paths"]["data_dir"])
    df = pd.read_csv(d / "processed" / "clean.csv", keep_default_na=False)
    pref = {"freemodel": 0, "mistral": 1, "groq": 1, "llm": 2, "heuristic": 3}
    best = {}
    for f in sorted((d / "coded").glob(f"cache_*_{S.PROMPT_HASH}_*.jsonl")):
        parts = f.stem.split("_")
        cname = parts[1] if len(parts) > 1 else "unknown"
        with f.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                pid, rec = j["post_id"], j["rec"]
                rank = pref.get(cname, 3)
                if pid not in best or rank < best[pid][0]:
                    best[pid] = (rank, rec, cname, parts[3:])
    rows = []
    for _, r in df.iterrows():
        if r["post_id"] not in best:
            continue
        _, rec, cname, tail = best[r["post_id"]]
        c = sanitise(rec, f"{r['title']} {r['text']}")
        if rec.get("_model"):
            model_label = f"{cname}/{rec['_model']}"
        elif cname == "llm":
            model_label = "/".join(tail)
        else:
            model_label = cfg["model"]
        c.update(post_id=r["post_id"], coder=cname, model=model_label,
                 prompt_hash=S.PROMPT_HASH)
        rows.append(c)
    outp = d / "coded" / "coded.csv"
    pd.DataFrame(rows).to_csv(outp, index=False)
    print(f"[code] consolidated {len(rows)}/{len(df)} posts into {outp}")
    return len(rows)
