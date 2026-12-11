> **WARNING - NOT REAL FINDINGS.** This report was produced from SYNTHETIC demo data coded by the keyword heuristic coder. Use it only to test the pipeline. Re-run on real collected data with the LLM coder before using any number in your assignment.

# Urban Company - Repeat-Booking Discovery Report

*Coded posts: 268 | relevant: 268 | UC-related (InstaHelp excluded): 268 | distinct authors: 268 | coder: heuristic (keyword-rules) | prompt e71860160e | quote-verification rate 100%*

Sources: {'play_store': 104, 'reddit': 54, 'app_store': 51, 'trustpilot': 32, 'youtube': 27}

## How to read this (bias controls)

- **Negativity bias:** Play Store reviews are re-weighted to the store's true star mix (applied); every theme counts *distinct authors* (breadth), shows a Wilson 95% interval, and is flagged `robust` only if it survives re-weighting.
- **Silent non-returners:** invisible by definition. We (1) analyse the *need side* (is UC even named when people ask who to call?), (2) separate `explicit` from `implied` evidence, (3) discount opportunity sizing for the observed-vs-population gap, and (4) label anything thin as a **hypothesis**, not a finding.
- Returned accounts: **84** vs non-returned accounts: **72**. Shares among these are *not* population rates.

## Q1. What do customers expect once a booking is complete?

#### Post-completion expectations

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| warranty_clarity | 106 | 5 | 42% | 36%-48% | 43% | True |
| next_service_reminder | 96 | 5 | 38% | 32%-44% | 39% | True |
| same_pro_rebook | 79 | 5 | 31% | 26%-37% | 32% | True |
| followup_check | 63 | 5 | 25% | 20%-30% | 23% | True |
| proof_of_work | 55 | 5 | 22% | 17%-27% | 23% | True |

**In their own words**
- *warranty_clarity* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)
- *warranty_clarity* - "The professional was great but every time a different person comes, I couldn't get the same pro." (play_store, electrician, Hyderabad)
- *next_service_reminder* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)
- *next_service_reminder* - "I never booked again, I just call my local guy when needed." (youtube, salon_women, Meerut)
- *same_pro_rebook* - "I booked electrician for the fan on Urban Company in Pune. In a pg. Saw an ad on Instagram. Service was okay. They left a" (reddit, electrician, Pune)
- *same_pro_rebook* - "The professional was great but every time a different person comes, I couldn't get the same pro." (play_store, electrician, Hyderabad)


## Q2. How do they decide a service is needed - and when?

#### Need triggers

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| breakdown_or_failure | 67 | 5 | 25% | 20%-31% | 27% | True |
| periodic_schedule | 60 | 5 | 22% | 18%-28% | 22% | True |
| seasonal_prep | 54 | 5 | 20% | 16%-25% | 21% | True |
| event_or_guests | 53 | 5 | 20% | 15%-25% | 20% | True |
| recommended_by_others | 53 | 5 | 20% | 15%-25% | 21% | True |

**In their own words**
- *breakdown_or_failure* - "No slots available on weekends and too many cancel and reschedule steps, uninstalled." (play_store, ac_repair_service, Hyderabad)
- *breakdown_or_failure* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)
- *periodic_schedule* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)
- *periodic_schedule* - "Every summer I rebook AC service, the app is easy and hassle free." (app_store, ac_repair_service, Delhi)
- *seasonal_prep* - "No slots available on weekends and too many cancel and reschedule steps, uninstalled." (play_store, ac_repair_service, Hyderabad)
- *seasonal_prep* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)


Recurrence interval mentioned, by category (authors):

| category | recurrence_interval | n_authors |
|---|---|---|
| ac_repair_service | yearly | 32 |
| deep_home_cleaning | yearly | 12 |
| plumber | yearly | 10 |
| electrician | yearly | 3 |
| salon_women | yearly | 3 |

## Q3. Who or what do they turn to for the same or a different service?

#### Next-need destination

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| neighbour_or_friend | 54 | 5 | 20% | 16%-25% | 21% | True |
| google_search_or_maps | 52 | 5 | 19% | 15%-25% | 20% | True |
| local_provider | 29 | 5 | 11% | 8%-15% | 11% | True |
| whatsapp_or_society_group | 17 | 5 | 6% | 4%-10% | 8% | True |
| previous_pro_direct | 5 | 3 | 2% | 1%-4% | 2% | True |

**In their own words**
- *neighbour_or_friend* - "I never booked again, I just call my local guy when needed." (reddit, plumber, Hyderabad)
- *neighbour_or_friend* - "We moved to a new flat." (youtube, plumber, Mumbai)
- *google_search_or_maps* - "Google it, or use Urban Company, though I forgot it exists half the time." (reddit, plumber, Bangalore)
- *google_search_or_maps* - "The professional was great but every time a different person comes, I couldn't get the same pro." (play_store, electrician, Hyderabad)
- *local_provider* - "I never booked again, I just call my local guy when needed." (youtube, salon_women, Meerut)
- *local_provider* - "I never booked again, I just call my local guy when needed." (reddit, plumber, Hyderabad)


| next_need_type | code | n_authors |
|---|---|---|
| different_service | google_search_or_maps | 11 |
| different_service | neighbour_or_friend | 2 |

## Q4. Why they did / did not book again - their words

#### Reasons for NOT returning

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| local_provider_default | 17 | 5 | 24% | 15%-35% | 22% | True |
| quality_or_redo_hassle | 16 | 5 | 22% | 14%-33% | 21% | True |
| support_or_refund_experience | 16 | 5 | 22% | 14%-33% | 21% | True |
| moved_or_context_change | 10 | 5 | 14% | 8%-24% | 11% | True |
| forgot_uc_or_no_prompt | 10 | 4 | 14% | 8%-24% | 15% | True |

**In their own words**
- *local_provider_default* - "I never booked again, I just call my local guy when needed." (youtube, salon_women, Meerut)
- *local_provider_default* - "I never booked again, I just call my local guy when needed." (reddit, plumber, Hyderabad)
- *quality_or_redo_hassle* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)
- *quality_or_redo_hassle* - "Had a redo issue and support kept asking for photos, took a week." (play_store, plumber, Gurgaon)
- *support_or_refund_experience* - "Had a redo issue and support kept asking for photos, took a week." (reddit, ac_repair_service, Hyderabad)
- *support_or_refund_experience* - "Had a redo issue and support kept asking for photos, took a week." (play_store, plumber, Gurgaon)


#### Reasons for returning

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| habit_or_routine | 41 | 5 | 49% | 38%-59% | 45% | True |
| range_of_services | 24 | 5 | 29% | 20%-39% | 26% | True |
| trust_or_safety | 24 | 5 | 29% | 20%-39% | 26% | True |
| good_quality | 23 | 5 | 27% | 19%-38% | 31% | True |
| same_pro_available | 23 | 5 | 27% | 19%-38% | 31% | True |

**In their own words**
- *habit_or_routine* - "Every summer I rebook AC service, the app is easy and hassle free." (app_store, ac_repair_service, Delhi)
- *habit_or_routine* - "Every summer I rebook AC service, the app is easy and hassle free." (reddit, ac_repair_service, Delhi)
- *range_of_services* - "We use UC regularly for cleaning and salon, I trust the verified professionals." (app_store, plumber, Meerut)
- *range_of_services* - "We use UC regularly for cleaning and salon, I trust the verified professionals." (reddit, plumber, Delhi)
- *trust_or_safety* - "We use UC regularly for cleaning and salon, I trust the verified professionals." (app_store, plumber, Meerut)
- *trust_or_safety* - "We use UC regularly for cleaning and salon, I trust the verified professionals." (reddit, plumber, Delhi)


## Q5. What they do outside the app

#### Off-app alternatives

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| neighbour_or_friend | 54 | 5 | 42% | 34%-51% | 43% | True |
| google_search_or_maps | 52 | 5 | 41% | 33%-49% | 41% | True |
| local_provider | 29 | 5 | 23% | 16%-31% | 22% | True |
| whatsapp_or_society_group | 17 | 5 | 13% | 8%-20% | 15% | True |
| previous_pro_direct | 5 | 3 | 4% | 2%-9% | 4% | True |

**In their own words**
- *neighbour_or_friend* - "I never booked again, I just call my local guy when needed." (reddit, plumber, Hyderabad)
- *neighbour_or_friend* - "We moved to a new flat." (youtube, plumber, Mumbai)
- *google_search_or_maps* - "Google it, or use Urban Company, though I forgot it exists half the time." (reddit, plumber, Bangalore)
- *google_search_or_maps* - "The professional was great but every time a different person comes, I couldn't get the same pro." (play_store, electrician, Hyderabad)
- *local_provider* - "I never booked again, I just call my local guy when needed." (youtube, salon_women, Meerut)
- *local_provider* - "I never booked again, I just call my local guy when needed." (reddit, plumber, Hyderabad)


Authors who say the professional's direct number replaced the app: **5**

## Q6. What separates returners from non-returners?

Smallest p-values first (Fisher exact, author-level). `rel_ratio` > 1 = more common among returners.

| dimension | code | pct_returned | pct_notreturned | rel_ratio | p_value |
|---|---|---|---|---|---|
| turn_to | local_provider | 0% | 24% | 0.02 | 0.00 |
| turn_to | whatsapp_or_society_group | 0% | 22% | 0.03 | 0.00 |
| expectations | same_pro_rebook | 45% | 12% | 3.48 | 0.00 |
| discovery_channel | society_or_neighbour | 0% | 18% | 0.03 | 0.00 |
| expectations | proof_of_work | 13% | 32% | 0.42 | 0.01 |
| need_triggers | seasonal_prep | 32% | 14% | 2.25 | 0.01 |
| turn_to | neighbour_or_friend | 14% | 32% | 0.46 | 0.01 |
| need_triggers | recommended_by_others | 14% | 32% | 0.46 | 0.01 |
| turn_to | previous_pro_direct | 0% | 7% | 0.08 | 0.02 |
| category | ac_repair_service | 46% | 28% | 1.65 | 0.02 |
| expectations | next_service_reminder | 31% | 50% | 0.62 | 0.02 |
| discovery_channel | google_search | 21% | 10% | 2.12 | 0.05 |

## Q7. Differences by category, city, household, discovery channel

| dimension | segment | n_authors | observed_return_share | top_reasons_not_return |
|---|---|---|---|---|
| category | ac_repair_service | 95 | 66% | quality_or_redo_hassle (7); support_or_refund_experience (7); local_provider_default (6) |
| category | deep_home_cleaning | 54 | 58% | forgot_uc_or_no_prompt (2); local_provider_default (2); support_or_refund_experience (2) |
| category | electrician | 33 | 47% | forgot_uc_or_no_prompt (4); booking_friction_or_slots (2); moved_or_context_change (2) |
| category | plumber | 56 | 41% | moved_or_context_change (6); quality_or_redo_hassle (5); local_provider_default (5) |
| category | salon_women | 30 | 41% | local_provider_default (3); quality_or_redo_hassle (2); support_or_refund_experience (2) |
| city | Bangalore | 33 | 45% | local_provider_default (3); support_or_refund_experience (3); quality_or_redo_hassle (3) |
| city | Delhi | 38 | 68% | forgot_uc_or_no_prompt (4); booking_friction_or_slots (1); local_provider_default (1) |
| city | Gurgaon | 41 | 50% | quality_or_redo_hassle (2); moved_or_context_change (2); support_or_refund_experience (2) |
| city | Hyderabad | 42 | 40% | booking_friction_or_slots (3); local_provider_default (3); support_or_refund_experience (3) |
| city | Meerut | 41 | 47% | local_provider_default (6); support_or_refund_experience (5); quality_or_redo_hassle (5) |
| city | Mumbai | 41 | 61% | moved_or_context_change (4); local_provider_default (2); booking_friction_or_slots (1) |
| city | Pune | 32 | 68% | booking_friction_or_slots (2); forgot_uc_or_no_prompt (1); local_provider_default (1) |
| household_type | couple_or_family | 42 | 54% | quality_or_redo_hassle (4); support_or_refund_experience (4); local_provider_default (2) |
| household_type | elderly_household | 50 | 66% | booking_friction_or_slots (2); local_provider_default (2); moved_or_context_change (2) |
| household_type | homeowner | 27 | 47% | local_provider_default (3); pro_direct_contact_offapp (3); booking_friction_or_slots (2) |
| household_type | pg_hostel | 38 | 44% | quality_or_redo_hassle (5); support_or_refund_experience (5); forgot_uc_or_no_prompt (3) |
| household_type | renter | 64 | 66% | booking_friction_or_slots (3); forgot_uc_or_no_prompt (3); local_provider_default (3) |
| household_type | single_professional | 44 | 35% | local_provider_default (6); quality_or_redo_hassle (3); moved_or_context_change (3) |
| discovery_channel | friend_family_referral | 40 | 55% | local_provider_default (3); moved_or_context_change (2); quality_or_redo_hassle (2) |
| discovery_channel | google_search | 50 | 72% | local_provider_default (3); booking_friction_or_slots (1); forgot_uc_or_no_prompt (1) |
| discovery_channel | social_media_or_ad | 49 | 52% | forgot_uc_or_no_prompt (4); local_provider_default (4); moved_or_context_change (2) |
| discovery_channel | society_or_neighbour | 14 | 0% | moved_or_context_change (2) |

## Q8. Consistent unmet needs

| label | n_authors | n_sources | example_need | example_quote |
|---|---|---|---|---|
| proactive, proactive reminders, reminders service, reminders | 49 | 5 | Proactive reminders when the next service is due | I never booked again, I just call my local guy when needed. |
| professional, save rebook, save, rebook favourite | 37 | 5 | Save and rebook a favourite professional easily | I booked electrician for the fan on Urban Company in Pune. In a pg. Saw an ad on Instagram. Service was okay. They left a |
| warranty status, warranty, status, place past | 35 | 5 | One place to see past jobs, invoices and warranty status | The professional was great but every time a different person comes, I couldn't get the same pro. |
| services, visit slot, slot, services visit | 31 | 5 | Book several services together in one visit/slot | Rebooked after support fixed my issue quickly, resolved my complaint in a day. |
| verified, verified professionals, uc regularly, trust verified | 21 | 4 | Proactive reminders when the next service is due | We use UC regularly for cleaning and salon, I trust the verified professionals. |
| quality great, service quality, quality, pro came | 21 | 4 | Proactive reminders when the next service is due | I booked again for a different service, quality was great and the same pro came. |
| post, service follow, post service, job | 21 | 5 | Post-service follow-up to confirm the job is OK | No slots available on weekends and too many cancel and reschedule steps, uninstalled. |
| week, took, took week, support kept | 15 | 5 | Proactive reminders when the next service is due | Had a redo issue and support kept asking for photos, took a week. |

## Silent-churner proxy: is UC in the consideration set at the moment of need?

_No data for this cut yet._

## Opportunity areas (ranked)

Uplift (pp of 90-day repeat rate) = (1 - baseline) x share of non-returners x observed-to-population discount x addressability x conversion lift. **Baseline, discount, addressability and lift are ASSUMPTIONS in config.yaml - replace the baseline with Urban Company's actual figure.**

| opportunity | n_authors | share_of_nonreturners | confidence | addressability | uplift_pp_low | uplift_pp_base | uplift_pp_high | priority_score | in_scope |
|---|---|---|---|---|---|---|---|---|---|
| forgot_uc_or_no_prompt | 10 | 15% | Medium | 0.70 | 0.19 | 0.38 | 0.76 | 0.23 | yes (customer-side) |
| local_provider_default | 17 | 22% | Medium | 0.40 | 0.16 | 0.31 | 0.63 | 0.09 | yes (customer-side) |
| support_or_refund_experience | 16 | 21% | Medium | 0.50 | 0.18 | 0.37 | 0.74 | 0.07 | yes (customer-side) |
| quality_or_redo_hassle | 16 | 21% | Medium | 0.40 | 0.15 | 0.30 | 0.59 | 0.06 | yes (customer-side) |
| booking_friction_or_slots | 8 | 9% | Low (hypothesis) | 0.50 | 0.08 | 0.15 | 0.31 | 0.02 | yes (customer-side) |
| pro_direct_contact_offapp | 5 | 7% | Low (hypothesis) | 0.40 | 0.05 | 0.09 | 0.19 | 0.01 | yes (customer-side) |
| moved_or_context_change | 10 | 11% | Medium | 0.10 | 0.02 | 0.04 | 0.08 | 0.01 | yes (customer-side) |

## AI Evidence Log

Full log with verbatim quotes, post IDs, prompt/model versions and validation status: `outputs/ai_evidence_log.csv`. Validation status: Hand-validated: category: kappa=1.00; return_status: kappa=0.85; household_type: kappa=1.00; discovery_channel: kappa=1.00.
