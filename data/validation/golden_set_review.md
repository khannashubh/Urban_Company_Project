# Golden set review: 20 hand-labelled posts vs. the engine

## Caveat on independence

I labelled these after seeing the engine's codes in `data/coded/coded.csv`, so the agreement figures below are probably optimistic. The sheet was meant to be blind. A fair check needs a second human (or a re-run) that labels the same 20 posts without seeing the AI columns.

## Agreement on the golden set (n = 20)

| Field | Agreement | Notes |
|---|---|---|
| relevant | 19/20 (95%) | Miss: 315c6350ecf4 (a technician, not a customer) |
| return_status | 18/20 (90%) | Misses: 78917cda8856, 315c6350ecf4 |
| category | 18/20 (90%) | Misses: f0fef787b9b7, ced0fd724642 |

Cohen's kappa is not reported. With 20 items and most labels concentrated on "unknown", kappa would be unstable and misleading. The multi-label fields (reasons, expectations, turn_to, need_triggers) were only spot-checked, not scored.

## Golden set

| post_id | Source | Text (abridged) | Human relevant | AI relevant | Human return_status | AI return_status | Human category | AI category |
|---|---|---|---|---|---|---|---|---|
| 387f9e76fd44 | Play | "Good work. Did not cheat." | T | T | ambiguous | ambiguous | unknown | unknown |
| 2abd3ef89855 | Play | "so difficult to book." | T | T | ambiguous | ambiguous | unknown | unknown |
| ceacaa106ee5 | Play | Asks if app is useful for home shifting | T | T | n/a | n/a | other | other |
| 633bd27e217e | Play | "bad for service guy's" | F | F | n/a | n/a | unknown | unknown |
| d915805ad437 | Play | Insta Help price tripled, "won't be able to use this" | T | T | not_returned | not_returned | instahelp | instahelp |
| 3151859032a6 | Play | Prefers local providers, uninstalling | T | T | not_returned | not_returned | unknown | unknown |
| 78917cda8856 | Play | ~2 yrs regular service, staff and time slots now unreliable | T | T | ambiguous | returned | instahelp | instahelp |
| 9453d44dcc9d | Play | Used 3 times, too expensive, stains left | T | T | returned | returned | bathroom/kitchen | bathroom/kitchen |
| 88e8b19b5241 | YouTube | "Third class. Where is repairing??" | T | T | ambiguous | ambiguous | ac_repair | ac_repair |
| f0fef787b9b7 | YouTube | Asks for customer care number (house-cleaning video) | T | T | ambiguous | ambiguous | house cleaning (deep clean) | unknown |
| aa5e45ed58ee | YouTube | "Bro company dekh ek anna ab" | F | F | n/a | n/a | unknown | unknown |
| a2782ce533bb | YouTube | Technician describing pest-control commissions | F | F | n/a | n/a | pest_control | pest_control |
| db7ed99121a3 | YouTube | Account blocked after 8 years | T | T | not_returned | not_returned | unknown | unknown |
| 315c6350ecf4 | YouTube | Technician describing UC's cut of earnings | F | T | n/a | not_returned | ac_repair | ac_repair |
| b89e4a4cb4ae | YouTube | Repeated a good Insta Help worker | T | T | returned | returned | instahelp | instahelp |
| 37d678ab37e2 | YouTube | "I always use urban company. In Kolkata..." | T | T | returned | returned | unknown | unknown |
| 7603a8fddca5 | Play | Price on visit higher than shown at booking | T | T | ambiguous | ambiguous | unknown | unknown |
| ced0fd724642 | YouTube | Unintelligible ("Ka ho satendar ihe hota") | F | F | n/a | n/a | unknown | bathroom/kitchen |
| 128a91d9d2ca | YouTube | "Dabur and nestle should sent their representatives" | F | F | n/a | n/a | unknown | unknown |
| 8724fb55bbfe | YouTube | Calls the service a fraud (Hindi script) | T | T | ambiguous | ambiguous | unknown | unknown |

## Where the engine failed

1. **Supply-side voices coded as customers (315c6350ecf4).** The author is a technician complaining about commissions. The engine marked them as a lapsed customer and included them in the not-returned count. This is the most serious failure because it inflates non-returners with people who are not customers.
2. **Tenure read as repeat booking (78917cda8856).** "Almost 2 yrs using their regular service" was coded as returned. The post describes past use and present dissatisfaction, with no statement that the author books again.
3. **Category inferred from the video title or from nothing.** On f0fef787b9b7 the engine left the category unknown even though the parent video is about house cleaning. On ced0fd724642 it assigned bathroom/kitchen cleaning to an unintelligible comment. The engine should use the parent context only when the comment itself does not contradict it, and should not guess from a gibberish post.
4. **Weak inference on very short posts.** On 387f9e76fd44 ("Good work. Did not cheat.") the engine coded reason = trust_or_safety. The post supports praise, not a reason to return. Multi-label reasons on one-line posts are probably the least reliable part of the output.

## Where I rejected or corrected AI output, and why

1. **Post 315c6350ecf4: changed relevant to False and return_status to not_applicable.** The codebook reserves return_status for the author's own booking behaviour. This author is a service provider describing their earnings, so they are not a customer and cannot be a non-returner. Keeping the engine's label would have counted a provider as a lapsed customer in Q6 (returners vs non-returners) and in the not-returned evidence used for opportunity sizing. The post may still be useful as supply-side context, which is why I did not drop it.

2. **Post 78917cda8856: changed return_status from returned to ambiguous.** The schema says "returned" requires the author to say they book again or use UC repeatedly. This author describes two years of past use and is now unhappy with time slots and staffing, with no statement about whether they will rebook. Counting it as returned would push the repeat rate up on the basis of tenure alone, which is the kind of overstatement the report is meant to avoid. I would still keep it in the complaint themes.

3. **Post ced0fd724642: changed category to unknown.** The text is not interpretable and the parent video was not provided as evidence for the comment. Assigning a category from nothing contaminates the segment tables in Q7. Setting it to unknown keeps the post out of category-specific counts.

## Next steps

Have a second person label these 20 posts blind, with the AI columns hidden, then compare. Then extend the sample to about 100 posts (`python -m engine.validate sample --n 100`) before drawing category or segment conclusions, and add a rule that supply-side authors are coded relevant = False, which would have prevented failure 1.
