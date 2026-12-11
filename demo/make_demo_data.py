"""SYNTHETIC demo data - for smoke-testing the pipeline ONLY. Nothing here is real customer evidence.
Every row has is_synthetic=True and the report prints a warning when it is present."""
import json
import random
from pathlib import Path

from engine.collect import COLS, make_post
import pandas as pd

CATS = {"ac_repair_service": ["AC service", "split AC servicing"], "deep_home_cleaning": ["deep cleaning of my flat", "sofa and home cleaning"],
        "plumber": ["plumber for a leak", "plumbing work"], "salon_women": ["salon at home facial", "waxing and manicure at home"],
        "electrician": ["electrician for the fan", "wiring fix"]}
CITIES = ["Bangalore", "Mumbai", "Delhi", "Pune", "Hyderabad", "Gurgaon", "Meerut"]
HOUSE = ["I live alone", "with my family and kids", "my parents are elderly", "in a rented flat", "in my own flat", "in a PG"]
CHAN = ["My friend recommended it.", "Saw an ad on Instagram.", "Googled and found it.", "", "", ""]
NOT = [
    "I never booked again, I just call my local guy when needed.",
    "Honestly forgot Urban Company exists until now, no reminder after the service.",
    "I didn't know they also do other services, thought UC was only for this.",
    "The professional was great but every time a different person comes, I couldn't get the same pro.",
    "Had a redo issue and support kept asking for photos, took a week. I haven't used it again.",
    "My neighbour recommended her own guy in our society whatsapp group so I stopped using UC.",
    "Prices are expensive compared to local so I went back to my local plumber.",
    "He gave me his number and now I call him directly.",
    "No need yet, it works fine, will think about it when it stops working.",
    "No slots available on weekends and too many cancel and reschedule steps, uninstalled.",
]
RET = [
    "I booked again for a different service, quality was great and the same pro came.",
    "Every summer I rebook AC service, the app is easy and hassle free.",
    "We use UC regularly for cleaning and salon, I trust the verified professionals.",
    "Rebooked after support fixed my issue quickly, resolved my complaint in a day.",
]
EXPECT = ["I expected a follow-up call after the service.", "Nobody explained the warranty or sent an invoice.",
          "Wish they would remind me when next service is due.", "They left a mess after the work.", ""]
UNMET = ["I wish I could save my favourite professional and rebook the same pro.",
         "Would love a yearly maintenance reminder so I know when the next service is due.",
         "Want all my past jobs and warranty in one place.", "Wish I could combine services in one visit.", ""]
NEED = ["The AC stopped working in summer.", "We had guests coming for Diwali.", "We moved to a new flat.",
        "The kitchen smelled and was dirty.", "", ""]
REC_THREADS = ["Who do you use for AC service in {c}?", "Reliable plumber recommendation in {c}?", "Any good home deep cleaning service in {c}?"]
REC_ANS = ["Urban Company worked fine for me last year.", "Ask in your society whatsapp group, my neighbour's guy is better than UC.",
           "I just call my local mechanic, never needed an app.", "Google it, or use Urban Company, though I forgot it exists half the time.",
           "My own plumber, I trust him more than any platform."]


def build(data_dir, n=320, seed=3):
    random.seed(seed)
    data_dir = Path(data_dir)
    rows = []
    for i in range(n):
        cat = random.choice(list(CATS))
        city = random.choice(CITIES)
        kind = random.random()
        if kind < 0.18:  # recommendation thread
            t = random.choice(REC_THREADS).format(c=city)
            for j in range(2):
                rows.append(make_post("forum", city.lower(), f"u{i}-{j}", f"2026-0{random.randint(1, 8)}-1{random.randint(0, 9)}",
                                      random.choice(REC_ANS), parent=t, synthetic=True))
            continue
        status = random.choices(["ret", "not", "amb"], [0.3, 0.5, 0.2])[0]
        body = f"I booked {random.choice(CATS[cat])} on Urban Company in {city}. {random.choice(HOUSE).capitalize()}. {random.choice(CHAN)} {random.choice(NEED)} "
        if status == "not":
            body += random.choice(NOT) + " "
        elif status == "ret":
            body += random.choice(RET) + " "
        else:
            body += "Service was okay. "
        body += random.choice(EXPECT) + " " + random.choice(UNMET)
        src = random.choices(["play_store", "app_store", "forum", "youtube", "trustpilot"], [0.4, 0.15, 0.2, 0.1, 0.15])[0]
        if src == "play_store":
            rating = random.choices([1, 2, 3, 4, 5], [0.4, 0.15, 0.1, 0.1, 0.25])[0]
        else:
            rating = random.randint(1, 5) if src in ("app_store", "trustpilot") else None
        rows.append(make_post(src, "demo", f"d{i}", f"2026-0{random.randint(1, 8)}-0{random.randint(1, 9)}",
                              body.strip(), rating=rating, parent="Urban Company review" if src == "youtube" else "", synthetic=True))
    (data_dir / "raw").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=COLS).to_csv(data_dir / "raw" / "demo_synthetic.csv", index=False)
    (data_dir / "meta").mkdir(parents=True, exist_ok=True)
    (data_dir / "meta" / "rating_histogram.json").write_text(json.dumps({"1": 20, "2": 6, "3": 6, "4": 12, "5": 56}))
    print(f"[demo] wrote {len(rows)} SYNTHETIC posts")
