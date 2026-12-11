"""
Job Follow-up Assistant - MVP server (standalone).

Serves mvp/index.html and exposes POST /api/plan.
- Uses FreeModel (Free_Model_API_Key from engine .env). AI-only, no rule-based fallback.

Constraints: does not contact Urban Company, book services, message professionals,
take actions on accounts, or scrape. Transforms only what the customer typed into
copy/paste guidance they can act on themselves.

Run:  python mvp/server.py   then open http://localhost:8000
"""
import json
import os
import sys
import urllib.request
from datetime import date
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.env import free_model_key, load_env  # noqa: E402

load_env()

PORT = int(os.environ.get("PORT", "8000"))
HOST = os.environ.get("HOST", "127.0.0.1")
FREEMODEL_BASE = os.environ.get("FREEMODEL_BASE", "https://freemodel.in/v1")
FREEMODEL_MODEL = os.environ.get("FREEMODEL_MODEL", "gpt-6-luna")
API_KEY = free_model_key() or ""

def llm_based(d):
    sel = d.get('what_you_want_choice', '').strip() or 'not specified'
    prompt = f"""You are a neutral assistant helping a customer who just had a home-service job and is deciding what to do next.
Rules (must follow): you must NOT book services, must NOT message anyone, must NOT take actions on any account, must NOT claim you contacted Urban Company or professionals. Only turn the customer's words into clear text they can use themselves. Use only the customer input below. Do not invent facts (names, numbers, policies) except standard, generic guidance.

The customer chose this outcome: "{sel}". Everything you output, especially the checklist, must directly support this exact outcome. Do NOT use redo language or redo steps unless the chosen outcome is a redo. Do not default to a generic checklist.

Return ONLY valid JSON (no markdown fences) with exactly these keys:
- "issues": list of 2-6 short strings. Identify concrete issues from what happened (quality/result gap, redo/warranty need, support/refund friction, clarity gaps, safety/cleanliness concerns if mentioned). Do not guess.
- "checklist": list of 4-7 short strings. The checklist MUST be driven by the selected outcome in "what they want now (selected outcome)" and adapted to what happened. Use the matching focus (do not give a generic redo checklist when the selection is different):
  * "A redo of the affected areas at no extra cost" -> document the exact gap with photos and dates; ask for a redo of those areas at no charge; confirm the scope and timing in writing.
  * "A partial or full refund" -> gather evidence (photos, dates, what was paid); note the amount and payment method; ask about the refund policy, eligibility and timeline; request a ticket/reference.
  * "A warranty/redo visit at a time that suits me" -> check the warranty/redo terms; offer suitable time windows; confirm coverage and scope in writing before the visit.
  * "A touch-up of the specific gap only" -> photograph the exact gap; limit the request to that spot; avoid a full rebooking or broad redo.
  * "A written timeline and confirmation" -> ask for a written timeline, a ticket/reference number, and a response deadline.
  * "To speak to a senior support person" -> note the ticket/reference; ask for escalation to a supervisor; request a callback window.
  * "Guidance only - I am deciding whether to come back" -> compare this outcome with alternatives; note pros and cons; decide before rebooking.
  * "Set reminder for my next service" -> plan the next cycle: note the interval, set a reminder, and list what to check before rebooking.
  * "Something else" or their own words -> build the checklist from what they wrote.
- "draft_note": a single polite message the customer can copy and send themselves (max 120 words). Include service, date if given, the issue in plain words, and what they want now. No invented promises; say "I would like..." / "Please advise...".
- "next_service_plan": list of 2-4 short strings. A simple next-time plan focused on continuity and clarity (note a trusted pro by name if they said keep same; if they said they do not want the same professional, include exactly "We will assign a new professional for your next service." as one item; if they asked for a reminder, include exactly "We will give you a reminder for your next service <the interval they chose>" as one item; compare quotes/scope before next booking; prefer written expectations). No booking language.

Customer input:
service: {d.get('service', '')}
date: {d.get('date', '')}
what happened: {d.get('what_happened', '')}
what they want now (selected outcome): {d.get('what_you_want_choice', '')}
what they want now (their own words): {d.get('what_you_want', '')}
reminder they asked for (how soon): {d.get('reminder_when', '')}
prefer same professional next time if good: {d.get('prefer_same_pro', '')}
"""
    body = json.dumps({"model": FREEMODEL_MODEL, "max_tokens": 900,
                       "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.3}).encode()
    req = urllib.request.Request(FREEMODEL_BASE.rstrip("/") + "/chat/completions", data=body,
                                 method="POST",
                                 headers={"Authorization": "Bearer " + API_KEY,
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        out = json.loads(r.read())
    text = out["choices"][0]["message"]["content"]
    start, end = text.find("{"), text.rfind("}")
    data = json.loads(text[start:end + 1])
    data["mode"] = "llm"
    return data


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, ctype, payload):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        pages = {"/": "index.html", "/index.html": "index.html", "/result.html": "result.html"}
        name = pages.get(path)
        if name and (HERE / name).exists():
            self._send(200, "text/html; charset=utf-8", (HERE / name).read_bytes())
        else:
            self._send(404, "text/plain", b"not found")

    def do_POST(self):
        if self.path != "/api/plan":
            return self._send(404, "text/plain", b"not found")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            d = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._send(400, "application/json", b'{"error":"bad json"}')
        job_date = str(d.get("date", "")).strip()
        if job_date:
            try:
                if date.fromisoformat(job_date) > date.today():
                    return self._send(
                        400, "application/json",
                        b'{"error":"The job date cannot be in the future. Please choose today or an earlier date."}')
            except ValueError:
                pass
        if not API_KEY:
            return self._send(
                500, "application/json",
                b'{"error":"AI key is not configured. Set Free_Model_API_Key in .env."}')
        try:
            result = llm_based(d)
        except Exception:
            return self._send(
                502, "application/json",
                b'{"error":"AI service failed. Please try again in a moment."}')
        self._send(200, "application/json", json.dumps(result).encode())


if __name__ == "__main__":
    print(f"Serving on http://{HOST}:{PORT}  (AI key: {'configured' if API_KEY else 'MISSING'})")
    HTTPServer((HOST, PORT), Handler).serve_forever()
