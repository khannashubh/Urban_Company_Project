# Urban Company - Repeat-Booking Discovery Report

*Coded posts: 2481/2481 (100%) | relevant: 1688 | UC-related (InstaHelp excluded): 1386 | distinct authors: 1687 | coders: {'freemodel': 1204, 'llm': 310, 'groq': 174} | models: {'freemodel/gpt-6-luna': 608, 'freemodel/deepseek-v4.1-flash-1017': 541, 'opencode/big-pickle': 310, 'groq/openai/gpt-oss-120b': 119, 'freemodel/claude-haiku-5.5': 55, 'groq/openai/gpt-oss-20b': 34, 'groq/qwen/qwen3.8-27b': 21} | prompt 8eba15bcd1 | quote-verification rate 98%*

Sources: {'play_store': 1162, 'youtube': 413, 'Trustpilot': 51, 'Consumer Complaints': 28, 'Reddit': 24, 'Apple App Store': 10}

## How to read this (bias controls)

- **Negativity bias:** Play Store reviews are re-weighted to the store's true star mix (applied); every theme counts *distinct authors* (breadth), shows a Wilson 95% interval, and is flagged `robust` only if it survives re-weighting.
- **Silent non-returners:** invisible by definition. We (1) analyse the *need side* (is UC even named when people ask who to call?), (2) separate `explicit` from `implied` evidence, (3) discount opportunity sizing for the observed-vs-population gap, and (4) label anything thin as a **hypothesis**, not a finding.
- Returned accounts: **34** vs non-returned accounts: **75**. Shares among these are *not* population rates.

## Q1. What do customers expect once a booking is complete?

#### Post-completion expectations

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| issue_resolution | 297 | 4 | 71% | 66%-75% | 46% | True |
| warranty_clarity | 52 | 2 | 12% | 10%-16% | 6% | False |
| clean_after | 40 | 3 | 10% | 7%-13% | 28% | True |
| proof_of_work | 38 | 2 | 9% | 7%-12% | 14% | True |
| followup_check | 28 | 2 | 7% | 5%-9% | 3% | False |

**In their own words**
- *issue_resolution* - "Will continue to engage their services" (play_store, unknown, unknown)
- *issue_resolution* - "Professional visited home for chimney repair . Only Damaged chimney. so l paid 219/- rs to have my kitchen chimney damaged???" (youtube, appliance_repair, unknown)
- *warranty_clarity* - "13 days now and still i am waiting for there response" (play_store, appliance_repair, unknown)
- *warranty_clarity* - "UC shamelessly sided with cleaning guy that 3 days warranty is over" (youtube, bathroom_kitchen_cleaning, n/s)
- *clean_after* - "Two weekends wasted because their professionals arrived without the necessary deep-cleaning equipment clearly advertised on their app." (play_store, deep_home_cleaning, unknown)
- *clean_after* - "criticises the quality and training of massage professionals" (Trustpilot, massage_spa, unknown)


## Q2. How do they decide a service is needed - and when?

#### Need triggers

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| breakdown_or_failure | 179 | 6 | 13% | 12%-15% | 8% | True |
| periodic_schedule | 50 | 3 | 4% | 3%-5% | 0% | False |
| visible_dirt_or_wear | 49 | 3 | 4% | 3%-5% | 3% | True |
| event_or_guests | 24 | 3 | 2% | 1%-3% | 2% | True |
| grooming_occasion | 24 | 2 | 2% | 1%-3% | 1% | False |

**In their own words**
- *breakdown_or_failure* - "so I booked a service request again" (play_store, ac_repair_service, unknown)
- *breakdown_or_failure* - "Mene 2 sal pehle electrician repairing ke liye banda bulaya tha ab uske bad 3-4 bar bulaya direct call krke." (youtube, electrician, unknown)
- *periodic_schedule* - "we can no longer book with same professional in the same package." (play_store, instahelp_quick_housekeeping, unknown)
- *periodic_schedule* - "criticises the quality and value of recurring house-help bookings, price increases, rescheduling restrictions, and inability to retain the same helper." (Apple App Store, instahelp_quick_housekeeping, n/s)
- *visible_dirt_or_wear* - "Two weekends wasted because their professionals arrived without the necessary deep-cleaning equipment clearly advertised on their app." (play_store, deep_home_cleaning, unknown)
- *visible_dirt_or_wear* - "Sir sirf andr clean kiya but baher to kuch bhi clean nhi kiya hai" (youtube, deep_home_cleaning, n/s)


Recurrence interval mentioned, by category (authors):

| category | recurrence_interval | n_authors |
|---|---|---|
| instahelp_quick_housekeeping | 1_4_weeks | 9 |
| instahelp_quick_housekeeping | same_week | 5 |
| water_purifier | 3_12_months | 5 |
| instahelp_quick_housekeeping | 1_3_months | 4 |
| deep_home_cleaning | 1_3_months | 2 |
| bathroom_kitchen_cleaning | 3_12_months | 2 |
| appliance_repair | 1_3_months | 2 |
| water_purifier | 1_4_weeks | 2 |
| water_purifier | 1_3_months | 2 |
| unknown | 1_3_months | 2 |
| instahelp_quick_housekeeping | yearly | 2 |
| bathroom_kitchen_cleaning | 1_3_months | 1 |

## Q3. Who or what do they turn to for the same or a different service?

#### Next-need destination

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| urban_company_app | 14 | 3 | 11% | 7%-17% | 10% | True |
| local_provider | 3 | 1 | 2% | 1%-7% | 3% | True |
| diy | 2 | 1 | 2% | 0%-5% | 2% | True |
| neighbour_or_friend | 1 | 1 | 1% | 0%-4% | 1% | True |
| other_platform | 1 | 1 | 1% | 0%-4% | 0% | False |

**In their own words**
- *urban_company_app* - "so I booked a service request again" (play_store, ac_repair_service, unknown)
- *urban_company_app* - "how to book them for full 3bhk house" (youtube, deep_home_cleaning, n/s)
- *local_provider* - "itne me maid lagao, roj sagai hogi" (youtube, deep_home_cleaning, unknown)
- *diy* - "Mene aona bathroom Pura while texting kerliya 15 minutes mai 0 rupees mai + harpik and brush ka barchar bus" (youtube, bathroom_kitchen_cleaning, unknown)
- *diy* - "Khud haath chala le bahin ..." (youtube, deep_home_cleaning, n/s)


| next_need_type | code | n_authors |
|---|---|---|
| same_service | urban_company_app | 9 |
| same_service | local_provider | 2 |
| same_service | diy | 1 |
| same_service | other_platform | 1 |

## Q4. Why they did / did not book again - their words

#### Reasons for NOT returning

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| quality_or_redo_hassle | 32 | 3 | 43% | 32%-54% | 49% | True |
| support_or_refund_experience | 30 | 4 | 40% | 30%-51% | 31% | True |
| price_perceived_higher | 26 | 3 | 35% | 25%-46% | 24% | True |
| booking_friction_or_slots | 15 | 3 | 20% | 13%-30% | 13% | True |
| local_provider_default | 12 | 2 | 16% | 9%-26% | 12% | True |

**In their own words**
- *quality_or_redo_hassle* - "Two weekends wasted because their professionals arrived without the necessary deep-cleaning equipment clearly advertised on their app." (play_store, deep_home_cleaning, unknown)
- *quality_or_redo_hassle* - "Unprofessional technicians. Staff uses abusive language and damaged the property as well. Technician fled away without service & forced to share OTP without resolutio. Inspite of repeated complaints at customer service nobody helped me out. please never avail any such service." (youtube, ac_repair_service, n/s)
- *support_or_refund_experience* - "Two weekends wasted because their professionals arrived without the necessary deep-cleaning equipment clearly advertised on their app." (play_store, deep_home_cleaning, unknown)
- *support_or_refund_experience* - "Step by step procedure only on youtube. I don't know in which city they offer this service. My experience is horrible in Chennai . I called not once or twice but three times. After opening the cover they informed me they need some parts not available with them. I made payment already as this is an online service. payment After that I called local authorised technician who fixed the issue." (youtube, ac_repair_service, Chennai)
- *price_perceived_higher* - "I shifted to other apps due to the pathetic customer service." (play_store, unknown, unknown)
- *price_perceived_higher* - "Faltu company hai bhai....ye ...uc sir customers aur khud ki sharto pr kaam deti hai ...technician ko choro ki tarah treat kia jaata hai urban me ...techniciann ki koi izzat nahi hoti...haalaaki texhinian se heee 10.000 ka 50 leadd pL wala dete hai aur 50 lead pe aur 100 rs kaat ye hai matlab 5000 aur 15000 + 40% jitnaa bhi kamaya hai usme se bhi uc khaa jaati hai" (youtube, ac_repair_service, n/s)


#### Reasons for returning

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| good_quality | 14 | 2 | 41% | 26%-58% | 81% | True |
| habit_or_routine | 8 | 2 | 24% | 12%-40% | 12% | True |
| range_of_services | 4 | 1 | 12% | 5%-27% | 6% | True |
| convenience_or_ease | 2 | 1 | 6% | 2%-19% | 3% | True |
| trust_or_safety | 2 | 1 | 6% | 2%-19% | 3% | True |

**In their own words**
- *good_quality* - "after 1st turn complete 2nd & 3rd turn they send unskilled staff" (play_store, deep_home_cleaning, unknown)
- *good_quality* - "I always use urban company. In Kolkata, their service is excellent." (youtube, unknown, Kolkata)
- *habit_or_routine* - "i always book service from here because this company staff is professional" (play_store, unknown, unknown)
- *habit_or_routine* - "I always use urban company. In Kolkata, their service is excellent." (youtube, unknown, Kolkata)
- *range_of_services* - "Have booked almost everything on this app convenient if you don't want the hassle to go out" (play_store, unknown, unknown)


## Q5. What they do outside the app

#### Off-app alternatives

| code | n_authors | n_sources | share | range | share_weighted | robust |
|---|---|---|---|---|---|---|
| local_provider | 3 | 1 | 50% | 19%-81% | 50% | True |
| diy | 2 | 1 | 33% | 10%-70% | 33% | True |
| neighbour_or_friend | 1 | 1 | 17% | 3%-56% | 17% | True |

**In their own words**
- *local_provider* - "itne me maid lagao, roj sagai hogi" (youtube, deep_home_cleaning, unknown)
- *diy* - "Mene aona bathroom Pura while texting kerliya 15 minutes mai 0 rupees mai + harpik and brush ka barchar bus" (youtube, bathroom_kitchen_cleaning, unknown)
- *diy* - "Khud haath chala le bahin ..." (youtube, deep_home_cleaning, n/s)


Authors who say the professional's direct number replaced the app: **24**

## Q6. What separates returners from non-returners?

Smallest p-values first (Fisher exact, author-level). `rel_ratio` > 1 = more common among returners.

| dimension | code | pct_returned | pct_notreturned | rel_ratio | p_value |
|---|---|---|---|---|---|
| expectations | same_pro_rebook | 21% | 1% | 10.86 | 0.00 |
| need_triggers | periodic_schedule | 21% | 3% | 6.51 | 0.00 |
| need_triggers | breakdown_or_failure | 12% | 39% | 0.33 | 0.01 |
| need_triggers | visible_dirt_or_wear | 9% | 3% | 3.04 | 0.17 |
| category | appliance_repair | 3% | 11% | 0.38 | 0.27 |
| category | plumber | 0% | 5% | 0.24 | 0.31 |
| category | bathroom_kitchen_cleaning | 9% | 4% | 2.17 | 0.37 |
| category | other | 3% | 8% | 0.50 | 0.43 |
| category | ac_repair_service | 6% | 12% | 0.57 | 0.50 |
| expectations | clean_after | 6% | 3% | 2.17 | 0.59 |
| discovery_channel | app_store_browse | 6% | 3% | 2.17 | 0.59 |
| category | salon_women | 6% | 3% | 2.17 | 0.59 |

## Q7. Differences by category, city, household, discovery channel

| dimension | segment | n_authors | observed_return_share | top_reasons_not_return |
|---|---|---|---|---|
| category | ac_repair_service | 81 | 18% | quality_or_redo_hassle (8); trust_or_safety_concern (5); support_or_refund_experience (5) |
| category | appliance_repair | 65 | 11% | price_perceived_higher (5); quality_or_redo_hassle (3); support_or_refund_experience (3) |
| category | bathroom_kitchen_cleaning | 75 | 50% | price_perceived_higher (1); quality_or_redo_hassle (1); trust_or_safety_concern (1) |
| category | carpenter | 14 | - | price_perceived_higher (1); support_or_refund_experience (1) |
| category | deep_home_cleaning | 189 | 31% | quality_or_redo_hassle (5); support_or_refund_experience (4); booking_friction_or_slots (3) |
| category | electrician | 12 | - | local_provider_default (2); price_perceived_higher (1); quality_or_redo_hassle (1) |
| category | massage_spa | 23 | - | support_or_refund_experience (2); booking_friction_or_slots (1); trust_or_safety_concern (1) |
| category | other | 52 | 14% | price_perceived_higher (3); booking_friction_or_slots (2); support_or_refund_experience (2) |
| category | pest_control | 12 | - |  |
| category | plumber | 20 | - | price_perceived_higher (3); booking_friction_or_slots (1); local_provider_default (1) |
| category | salon_men | 5 | - | price_perceived_higher (1) |
| category | salon_women | 20 | - | booking_friction_or_slots (1); other (1); quality_or_redo_hassle (1) |
| category | water_purifier | 56 | 20% | support_or_refund_experience (4); quality_or_redo_hassle (2); local_provider_default (1) |
| city | unspecified | 152 | 33% | support_or_refund_experience (3); booking_friction_or_slots (2); quality_or_redo_hassle (2) |
| household_type | couple_or_family | 7 | - |  |
| discovery_channel | app_store_browse | 86 | - | price_perceived_higher (1); quality_or_redo_hassle (1); trust_or_safety_concern (1) |
| discovery_channel | offline_or_other | 7 | - | local_provider_default (2); price_perceived_higher (1); support_or_refund_experience (1) |

## Q8. Consistent unmet needs

| label | n_authors | n_sources | example_need | example_quote |
|---|---|---|---|---|
| service, professional, pricing, professionals | 595 | 3 | Better-trained service professionals | v poor services, totally untrained staff. their behaviour is rude . v slow in their work. |
| booking, slots, cancelled, available | 126 | 3 | Accurate refund status and timely processing for cancelled bookings | the team comes they see the size and run away as it happened to us day before. |
| cleaning, bathroom, bathroom cleaning, cleaning service | 81 | 2 | Thorough removal of dust and sand during house cleaning | after 1st turn complete 2nd & 3rd turn they send unskilled staff |
| support, human support, responsive, human | 69 | 3 | Fair cancellation policy and effective chat support for unreachable customers | There is hardly a chance you get to interact with human agent! |
| customer, customer support, support, customer care | 59 | 3 | responsive customer care | I had to urgently book another professional from another app |
| availability, service availability, service, cleaning service | 52 | 2 | Service availability information for their city | We need INSTAHELP in JAIPUR, Mansarovar, Rajasthan. |
| lower, lower service, service, service pricing | 47 | 2 | Lower service prices | service is good but company price is very much high |
| resolution, complaint, complaint resolution, resolution repeat | 16 | 3 | Complete execution of all booked cleaning tasks | I shifted to other apps due to the pathetic customer service. |

## Silent-churner proxy: is UC in the consideration set at the moment of need?

| category | n_authors | uc_named_share |
|---|---|---|
| deep_home_cleaning | 40.00 | 40% |
| instahelp_quick_housekeeping | 39.00 | 44% |
| bathroom_kitchen_cleaning | 16.00 | 56% |
| other | 6.00 | 0% |
| ac_repair_service | 4.00 | 0% |
| appliance_repair | 3.00 | 33% |
| electrician | 2.00 | 0% |
| water_purifier | 2.00 | 0% |
| carpenter | 1.00 | 0% |
| massage_spa | 1.00 | 0% |
| pest_control | 1.00 | 100% |
| plumber | 1.00 | 0% |

## Real problem definition (from the data)

The headline below is computed from coded non-returners, not hand-written. `no_new_need_yet`, `moved_or_context_change` and pricing are separated out so the problem statement reflects addressable churn.

| metric | value | detail |
|---|---|---|
| uc_non_returners_analysed | 75 | Distinct authors coded as not returned |
| real_problems_found | 5 | Addressable themes with Medium/High confidence |
| top_problem | quality_or_redo_hassle | Poor job quality and redo/warranty friction erode repeat trust. |
| top_problem_share_of_nonreturners | 0.49 | 32 authors, High |
| addressable_churn_share | 0.84 | Share of non-returners explained by addressable problems |
| no_new_need_share | 0.00 | Not a failure - no need in the window |
| pricing_out_of_scope_share | 0.24 | Recorded but not a product lever |
| moved_context_share | 0.00 | Not addressable |
| uc_named_in_need_moments | 0.38 | Weighted share of need/recommendation moments where UC is named |
| core_problem_statement | 49% of non-returners point to: Poor job quality and redo/warranty friction erode repeat trust. Solving it is estimated to add 0.69 pp to the 90-day repeat rate (base scenario; assumptions in config.yaml). | Data-driven headline |
| recommended_focus | Stronger quality checklists, one-tap no-friction redo/warranty, and post-job verification. | Highest-priority solution area |

### Ranked real problems

| rank | problem | n_authors | n_sources | share_of_nonreturners | explicit_evidence_share | confidence | uplift_pp_base | priority_score |
|---|---|---|---|---|---|---|---|---|
| 1 | quality_or_redo_hassle | 32 | 3 | 49% | 72% | High | 0.69 | 0.23 |
| 2 | support_or_refund_experience | 30 | 4 | 31% | 60% | High | 0.55 | 0.18 |
| 3 | trust_or_safety_concern | 11 | 3 | 26% | 82% | Medium | 0.36 | 0.11 |
| 4 | booking_friction_or_slots | 15 | 3 | 13% | 53% | Medium | 0.22 | 0.07 |
| 5 | local_provider_default | 12 | 2 | 12% | 17% | Medium | 0.17 | 0.05 |

- **quality_or_redo_hassle** - Poor job quality and redo/warranty friction erode repeat trust.  
  Quote: "Two weekends wasted because their professionals arrived without the necessary deep-cleaning equipment clearly advertised on their app." (play_store)  
  Recommended: Stronger quality checklists, one-tap no-friction redo/warranty, and post-job verification.  
  Test: A/B: checklist + one-tap redo vs current warranty flow.

- **support_or_refund_experience** - A bad support or refund experience stops the next booking.  
  Quote: "Two weekends wasted because their professionals arrived without the necessary deep-cleaning equipment clearly advertised on their app." (play_store)  
  Recommended: Faster in-app resolution, refund tracking and proactive follow-up on complaints.  
  Test: A/B: proactive complaint follow-up and refund tracking.

- **trust_or_safety_concern** - Safety, trust or privacy concerns block the next booking.  
  Quote: "Enough to make us stop using UC services with a rare exception now and then." (play_store)  
  Recommended: Stronger safety and verification cues, pro profiles, guarantees and privacy controls.  
  Test: A/B: safety/verification proof in repeat prompts.

- **booking_friction_or_slots** - Booking friction (slots, cancellations, steps) blocks repeat booking.  
  Quote: "Shifting to NoBroker and any other app which gives Cash Option" (play_store)  
  Recommended: Faster rebooking, saved addresses/slots, fewer steps and more reliable slot availability.  
  Test: A/B: one-tap rebook with saved slot vs full booking flow.

- **local_provider_default** - A trusted local provider becomes the default at the next need.  
  Quote: "there are my vendors who offer same or better service for a better price" (play_store)  
  Recommended: Earn the local switch by making verified pros, neighbourhood proof and guarantees visible.  
  Test: A/B: trust proof (guarantee, verified pro) on repeat prompts.

## Opportunity areas (ranked)

Uplift (pp of 90-day repeat rate) = (1 - baseline) x share of non-returners x observed-to-population discount x addressability x conversion lift. **Baseline, discount, addressability and lift are ASSUMPTIONS in config.yaml - replace the baseline with Urban Company's actual figure.**

| rank | opportunity | problem_type | n_authors | share_of_nonreturners | confidence | addressability | effort_1to3 | uplift_pp_low | uplift_pp_base | uplift_pp_high | priority_score | in_scope |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | quality_or_redo_hassle | addressable churn | 32 | 49% | High | 0.40 | 3 | 0.34 | 0.69 | 1.38 | 0.23 | yes (customer-side) |
| 2 | support_or_refund_experience | addressable churn | 30 | 31% | High | 0.50 | 3 | 0.27 | 0.55 | 1.09 | 0.18 | yes (customer-side) |
| 3 | trust_or_safety_concern | addressable churn | 11 | 26% | Medium | 0.40 | 2 | 0.18 | 0.36 | 0.72 | 0.11 | yes (customer-side) |
| 4 | booking_friction_or_slots | addressable churn | 15 | 13% | Medium | 0.50 | 2 | 0.11 | 0.22 | 0.44 | 0.07 | yes (customer-side) |
| 5 | local_provider_default | addressable churn | 12 | 12% | Medium | 0.40 | 2 | 0.08 | 0.17 | 0.34 | 0.05 | yes (customer-side) |
| 6 | pro_direct_contact_offapp | addressable churn | 1 | 3% | Low (hypothesis) | 0.40 | 2 | 0.02 | 0.04 | 0.09 | 0.01 | yes (customer-side) |
| 7 | app_ux_or_bug | addressable churn | 1 | 0% | Low (hypothesis) | 0.60 | 2 | 0.00 | 0.01 | 0.02 | 0.00 | yes (customer-side) |
| 8 | price_perceived_higher | out of scope (pricing) | 26 | 24% | Medium | 0.00 | 2 | 0.00 | 0.00 | 0.00 | 0.00 | NO - pricing lever |

## Data-driven evaluations

Automated checks on data volume, coverage, coding quality, validation, bias controls, statistics and opportunity readiness. PASS = decision-grade, WARN = usable with caveats, FAIL = not decision-grade.

| category | metric | value | target | status | interpretation |
|---|---|---|---|---|---|
| Data volume | coded_posts | 2481 | >= 500 | PASS | Total posts successfully coded by the AI coder |
| Coverage | coded_share_of_clean | 1.00 | >= 0.95 | PASS | 2481 of 2481 collected posts coded |
| Coding quality | heuristic_fallback_share | 0.00 | 0 | PASS | Share coded by keyword rules instead of an LLM (not valid evidence) |
| Coding quality | coder_mix | mixed | single coder | WARN | Coders used: {'freemodel': 1204, 'llm': 310, 'groq': 174}. Findings pool comparable LLM codings. |
| Data volume | relevant_posts | 1688 | >= 300 | PASS | Posts the coder judged relevant to home services |
| Data volume | uc_related_posts | 1618 | >= 200 | PASS | UC-related posts used for repeat-booking analysis |
| Data volume | distinct_authors | 1687 | >= 200 | PASS | Breadth control: one vote per author |
| Coverage | sources_present | 6 | >= 3 | PASS | Sources: {'play_store': 1162, 'youtube': 413, 'Trustpilot': 51, 'Consumer Complaints': 28, 'Reddit': 24, 'Apple App Store': 10} |
| Coverage | date_span_days | 1520 | >= 180 | PASS | History covered by the collected posts |
| Coding quality | quote_verification_rate | 0.98 | >= 0.90 | PASS | Share of quotes that are verbatim substrings of the post |
| Coding quality | mean_confidence | 0.74 | >= 0.70 | PASS | Average coder self-confidence |
| Coding quality | high_confidence_share | 0.62 | >= 0.50 | PASS | Share of codings with confidence >= 0.7 |
| Coding quality | real_data | yes | yes | PASS | Synthetic demo data cannot support real findings |
| Validation | human_validation_kappa | not run | >= 0.60 | WARN | No blind human labels yet; run python -m engine.validate sample |
| Validation | model_agreement_min_kappa | not run | >= 0.50 | WARN | Optional second-model comparison not run |
| Bias control | rating_reweighting | applied | applied | PASS | Play Store re-weighted to the store's true star mix |
| Bias control | robust_top_themes_share | 0.88 | >= 0.60 | PASS | Top non-return themes that survive rating re-weighting |
| Bias control | explicit_evidence_top_opps | 0.57 | >= 0.40 | PASS | Top opportunities backed by explicit statements |
| Opportunity | addressable_churn_share | 0.84 | >= 0.30 | PASS | Share of non-returners with at least one addressable problem |
| Opportunity | real_problems | 5 | >= 2 | PASS | Addressable Medium/High-confidence problems |
| Opportunity | in_scope_opportunities | 7 | >= 3 | PASS | Customer-side, non-pricing opportunities |
| Opportunity | medium_high_confidence_opps | 6 | >= 1 | PASS | Opportunities with Medium or High confidence |
| Opportunity | top_problem_base_uplift_pp | 0.69 | info | PASS | Estimated base-scenario uplift of the top problem |
| Statistics | significant_return_differences_p05 | 3 | >= 3 | PASS | Feature differences that pass Fisher exact p<0.05 |
| Statistics | categories_with_medium_breadth | 12 | >= 2 | PASS | Categories with enough authors to compare |
| Silent churn | uc_named_in_need_moments | 0.38 | info | WARN | When a need arises, how often UC is in the consideration set |
| Overall | checks_passed | 22 |  | PASS | Automated checks passed |
| Overall | checks_warned | 4 |  | WARN | Checks needing attention |
| Overall | checks_failed | 0 |  | PASS | Checks that failed |
| Overall | overall_grade | WARN |  | WARN | PASS = no failures and few warnings; WARN = usable with caveats; FAIL = not decision-grade |

## AI Evidence Log

Full log with verbatim quotes, post IDs, prompt/model versions and validation status: `outputs/ai_evidence_log.csv`. Validation status: NOT YET VALIDATED - run validate.
