"""Codebook: single source of truth for the coding schema, taxonomies and LLM prompt.

Every post is coded against these closed vocabularies (plus a few free-text fields).
Changing anything here changes PROMPT_HASH, which invalidates the coding cache and is
recorded in the AI Evidence Log.
"""
import hashlib
import json

CATEGORIES = {
    "ac_repair_service": "AC service / repair / installation",
    "deep_home_cleaning": "Full-home, sofa, carpet or deep cleaning",
    "bathroom_kitchen_cleaning": "Bathroom or kitchen cleaning",
    "plumber": "Plumbing",
    "electrician": "Electrician, fans, wiring",
    "carpenter": "Carpentry / furniture work",
    "salon_women": "Women's salon / beauty / grooming at home",
    "salon_men": "Men's salon / grooming at home",
    "massage_spa": "Massage / spa at home",
    "appliance_repair": "Washing machine, fridge, geyser etc. (not AC)",
    "pest_control": "Pest control",
    "painting": "Painting / waterproofing / renovation",
    "water_purifier": "RO / water purifier service",
    "instahelp_quick_housekeeping": "Quick-service housekeeping (InstaHelp) - EXCLUDED from the metric",
    "other": "Other home service",
    "unknown": "Category not stated",
}

HOUSEHOLDS = {
    "single_professional": "Lives alone / bachelor / working single",
    "couple_or_family": "Spouse, kids or joint family at home",
    "elderly_household": "Elderly parents or elderly person living at home",
    "renter": "Tenant / rented flat (landlord context)",
    "homeowner": "Owns the home",
    "pg_hostel": "PG / hostel / shared accommodation",
    "unknown": "Not stated",
}

CHANNELS = {
    "friend_family_referral": "Heard about UC from friend / family / colleague",
    "society_or_neighbour": "Society RWA group, neighbour",
    "google_search": "Found via Google / web search",
    "social_media_or_ad": "Instagram / YouTube / ad / influencer",
    "app_store_browse": "Found in Play Store / App Store",
    "offline_or_other": "Hoarding, flyer, pro walk-in, other",
    "unknown": "Not stated",
}

STAGES = {
    "need_trigger": "Describing why/when they needed a service",
    "booking": "Booking journey / slot / app flow",
    "service_delivery": "The visit itself and the professional",
    "post_completion": "After the job: follow-up, warranty, invoice, support, rating",
    "rebooking": "Booking again / trying to rebook",
    "next_need": "A later or different need, asking who to use",
    "churn_reflection": "Reflecting on why they stopped / did not return",
    "other": "None of the above",
}

EXPECTATIONS = {  # Q1: what customers expect once a booking is complete
    "followup_check": "Expects a check-in / follow-up after the job (did it work, any issue?)",
    "warranty_clarity": "Expects clear warranty / redo / guarantee terms and an easy claim",
    "same_pro_rebook": "Wants to rebook / reach the same professional",
    "proof_of_work": "Expects report, photos, invoice or explanation of what was done",
    "clean_after": "Expects site left clean, no mess or damage",
    "next_service_reminder": "Expects reminder / advice on when the next service is due",
    "issue_resolution": "Expects fast, fair resolution if something is wrong",
    "aftercare_advice": "Expects tips / after-care advice (usage, maintenance)",
    "nothing": "No post-completion expectation expressed",
}

NEED_TRIGGERS = {  # Q2: how customers decide a service is needed
    "breakdown_or_failure": "Something stopped working / leaking / broken",
    "seasonal_prep": "Season change (summer AC, monsoon leaks, Diwali cleaning)",
    "periodic_schedule": "Habit / calendar cycle (every 6 months, yearly)",
    "event_or_guests": "Festival, guests, wedding, party",
    "move_in_out": "Moving in/out, new flat, handover",
    "visible_dirt_or_wear": "Home looks dirty / smells / worn",
    "pests_or_health": "Pests, allergy, hygiene worry",
    "grooming_occasion": "Personal grooming need or occasion",
    "recommended_by_others": "Someone suggested it / saw it in a group",
    "one_off_project": "Renovation, repair project, installation",
    "none_stated": "No trigger stated",
}

TURN_TO = {  # Q3 / Q5: who or what they turn to for the next need
    "urban_company_app": "Opens / rebooks on Urban Company",
    "previous_pro_direct": "Calls the same professional directly (off-app)",
    "local_provider": "Local mechanic / plumber / parlour / shop they know",
    "neighbour_or_friend": "Neighbour, friend, colleague recommendation",
    "family": "Family member",
    "whatsapp_or_society_group": "WhatsApp / RWA / community group or Facebook group",
    "google_search_or_maps": "Google, Maps, JustDial, Sulekha",
    "other_platform": "Another app / marketplace (competitor)",
    "brand_service_centre": "Manufacturer / brand service centre",
    "diy": "Does it themselves",
    "unknown": "Not stated",
}

REASONS_NOT_RETURN = {  # Q4 / Q6
    "no_new_need_yet": "Simply had no new need within the window",
    "forgot_uc_or_no_prompt": "Forgot UC / nothing prompted them to come back",
    "unaware_other_categories": "Did not know UC offers other services",
    "wanted_same_pro_unavailable": "Wanted the same professional but could not get them",
    "quality_or_redo_hassle": "Poor job quality, redo / warranty hassle",
    "support_or_refund_experience": "Bad support or refund experience",
    "price_perceived_higher": "Thinks UC is costlier than local (pricing - OUT OF SCOPE as a lever)",
    "local_provider_default": "Trusted local provider / neighbour is the default",
    "pro_direct_contact_offapp": "Professional gave number; now books directly",
    "booking_friction_or_slots": "Hard to book: slots, cancellations, reschedules, app steps",
    "trust_or_safety_concern": "Safety / trust / privacy concern",
    "app_ux_or_bug": "App bug, login, payment or UX problem",
    "moved_or_context_change": "Moved city/home or circumstances changed",
    "other": "Other reason",
}

REASONS_RETURN = {
    "good_quality": "Quality / outcome was good",
    "trust_or_safety": "Verified professionals, feels safe",
    "convenience_or_ease": "Easy to book, on-time, hassle-free",
    "same_pro_available": "Could get the same professional again",
    "range_of_services": "Uses it for many different services",
    "reliable_support": "Issues were resolved properly",
    "habit_or_routine": "Routine / scheduled use",
    "other": "Other reason",
}

TIME_INTERVALS = ["same_week", "1_4_weeks", "1_3_months", "3_12_months", "yearly", "unspecified"]
NEXT_NEED_TYPES = ["same_service", "different_service", "unspecified"]
RETURN_STATUS = {
    "returned": "Author says they booked again / use UC repeatedly",
    "not_returned": "Author says (or clearly implies) they did not book again",
    "ambiguous": "A UC customer but repeat behaviour unclear",
    "not_applicable": "Not a UC customer account (e.g. generic advice thread)",
}
RETURN_EVIDENCE = ["explicit", "implied", "none"]
SENTIMENT = ["negative", "neutral", "positive"]

LIST_FIELDS = {
    "expectations": EXPECTATIONS,
    "need_triggers": NEED_TRIGGERS,
    "turn_to": TURN_TO,
    "reasons_not_return": REASONS_NOT_RETURN,
    "reasons_return": REASONS_RETURN,
}
ENUM_FIELDS = {
    "category": list(CATEGORIES),
    "household_type": list(HOUSEHOLDS),
    "discovery_channel": list(CHANNELS),
    "journey_stage": list(STAGES),
    "return_status": list(RETURN_STATUS),
    "return_evidence": RETURN_EVIDENCE,
    "next_need_type": NEXT_NEED_TYPES,
    "recurrence_interval": TIME_INTERVALS,
    "sentiment": SENTIMENT,
}
BOOL_FIELDS = ["relevant", "is_urban_company", "is_recommendation_request",
               "uc_named_as_option", "offapp_direct_pro_contact"]
TEXT_FIELDS = ["city", "return_evidence_quote", "unmet_need", "own_words_reason",
               "quote", "english_gloss"]

ALL_DEFS = {}
for _d in (CATEGORIES, HOUSEHOLDS, CHANNELS, EXPECTATIONS, NEED_TRIGGERS, TURN_TO,
           REASONS_NOT_RETURN, REASONS_RETURN):
    ALL_DEFS.update(_d)


def tool_schema():
    props = {b: {"type": "boolean"} for b in BOOL_FIELDS}
    for f, vals in ENUM_FIELDS.items():
        props[f] = {"type": "string", "enum": vals}
    for f, d in LIST_FIELDS.items():
        props[f] = {"type": "array", "items": {"type": "string", "enum": list(d)}}
    for t in TEXT_FIELDS:
        props[t] = {"type": "string"}
    props["confidence"] = {"type": "number", "minimum": 0, "maximum": 1}
    return {
        "name": "record_coding",
        "description": "Record the structured coding of one public post.",
        "input_schema": {"type": "object", "properties": props, "required": list(props)},
    }


def _block(title, d):
    return f"{title}: " + ", ".join(d)


FIELDS = list(tool_schema()["input_schema"]["properties"])

SYSTEM_PROMPT = f"""You are a qualitative research coder for a product team studying why customers of
Indian home-service platforms (mainly Urban Company, "UC", formerly UrbanClap) do or do not book a
second service within 90 days of a completed booking.

You receive a JSON array of public posts (app reviews, YouTube comments, complaint-forum posts, social posts).
Each may be English, Hindi (Devanagari) or Hinglish. Code ONLY what the text supports.

RULES
1. Never invent. If a field is not stated, use "unknown"/"unspecified"/"none"/empty list. Do not
   infer a city, household or channel from weak hints.
2. return_status: "returned" or "not_returned" only if the author describes their OWN behaviour.
   Use return_evidence="explicit" when stated outright ("never booked again", "I rebook every
   summer"), "implied" when strongly suggested ("now I just call my own AC guy"), else "none".
   A generic advice/recommendation request from a non-customer is "not_applicable".
3. A review that is only about a single bad job with no information on later behaviour is "ambiguous".
4. is_recommendation_request = the author is asking who/what to use for a service. uc_named_as_option
   = UC is mentioned (by anyone) as a candidate in that need-moment.
5. reasons_*: use the closed vocabularies; pick only reasons the author actually gives (max 3).
   Price complaints are coded as price_perceived_higher (it is recorded even though pricing is
   out of scope for solutions).
6. unmet_need: ONE short normalised phrase (<=20 words) describing something the customer wishes
   existed / was easier, in neutral product language. Empty string if none.
7. own_words_reason: the author's reason for returning / not returning, paraphrased in <=25 words
   in their voice. Empty if none.
8. quote: a VERBATIM contiguous excerpt (<=25 words) copied exactly from the post that best
   supports your coding (original language, no edits). If the post is not in English also give
   english_gloss. Empty quote only if the post has nothing usable.
9. relevant=false for spam, ads, job-seeker posts, professionals talking about their own work,
   or posts unrelated to booking home services.
10. Be conservative: confidence in [0,1] reflects how clearly the text supports the coding.

CODEBOOK
{_block("category", CATEGORIES)}
InstaHelp (instahelp_quick_housekeeping) is excluded from the repeat-booking metric but still code it.
{_block("household_type", HOUSEHOLDS)}
{_block("discovery_channel", CHANNELS)}
{_block("journey_stage", STAGES)}
{_block("expectations (what the customer expects once the booking is complete)", EXPECTATIONS)}
{_block("need_triggers (why/when they decide a service is needed)", NEED_TRIGGERS)}
{_block("turn_to (who/what they use for the next need)", TURN_TO)}
{_block("reasons_not_return", REASONS_NOT_RETURN)}
{_block("reasons_return", REASONS_RETURN)}
{_block("return_status", RETURN_STATUS)}
next_need_type: same_service | different_service | unspecified
recurrence_interval (how soon / how often they say the need recurs): {", ".join(TIME_INTERVALS)}

OUTPUT FORMAT
Return ONLY a JSON array with exactly one object per input post, in the same order.
Each object MUST have a "post_id" key copied from the input plus every one of these keys:
{", ".join(FIELDS)}
Use double-quoted JSON. No markdown fences, no prose, no tool calls."""

PROMPT_HASH = hashlib.sha256(
    (SYSTEM_PROMPT + json.dumps(tool_schema(), sort_keys=True)).encode()
).hexdigest()[:10]
