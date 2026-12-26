# Zippto Night Owl: are late-night orders making or losing money?

## CFO memo

**Decision: do not keep night delivery as it runs today, and do not shut all of it. (1) End free night delivery now. (2) Pause nights in Gurugram and Hyderabad. (3) Keep Bengaluru and Mumbai, with a review after 4 weeks against a floor of 37 orders per store-night.**

**Evidence**
1. **Night loses money once stores are counted.** Each night order earns ₹48.7 after rider and packaging, but the store costs ₹70.2 per order, so the result is **−₹21.5 per order** (day: +₹97.2). That is about ₹6.3 lakh lost in 8 weeks. Gurugram (−₹50.7) and Hyderabad (−₹52.1) cause 84% of it. They average 23 orders per store-night.
2. **Free delivery buys orders that fade and costs margin.** Night orders per user rose 14.9%, but the weekly lift fell from 37% in week 1 to 0% in week 8. Total margin per user was ₹7.47 lower (95% CI ₹1.16 to ₹13.77).
3. **No proof of a wider habit.** Free delivery did not raise the share of users ordering at night (+0.35 points, p=0.38) or their day orders (+0.95%, p=0.28). 85.7% of night customers repeated, but weekly night customers slipped from about 3,190 to 2,960.

**Why Bengaluru and Mumbai stay.** With the fee charged, a night order earns about ₹62 before store cost, so a store breaks even at about 37 orders a night (2,300 ÷ 62). Bengaluru averages 45 and Mumbai 40; Gurugram and Hyderabad about 23. This is a projection from the control group, not an observed result, and Mumbai's cushion is thin.

**Risks**
- Demand may fall more than expected without free delivery.
- Customers lost in Gurugram and Hyderabad may also order less by day. We did not test closing nights.
- The data covers 8 weeks and no full season.
- Counting refunds against margin makes night worse (−₹34.4 per order).

**Next test:** in Gurugram and Hyderabad, check whether fewer night stores could serve the same demand before closing permanently.

## M1. Data quality
| Issue | Rows affected (raw) | Fix |
|---|---|---|
| Duplicate order rows (1,133 exact copies; the rest differ in time format or city spelling) | 3,702 (incl. 123 refund rows) | Convert to IST, keep one row per `order_id` + `status` |
| UTC and IST mixed (`legacy_pos` ends in `Z`) | 102,224 | Add 5h30 |
| City spellings (BLR, Bombay, Gurgaon, `Hyd`, case, trailing space) | 102,359 | Map to 4 names |
| Test orders (`is_test`, ₹1, customer `C_TEST_QA`) | 917 (900 after de-duplication) | Remove |
| Refunds as negative rows with id `<order>-R` | 10,128 (10,005 after de-duplication) | Strip `-R`, join to the original order; use its date and city |
| Cancelled orders | 8,793 (8,661 after cleaning) | Exclude from delivered metrics |

**Counts:** 340,249 raw rows → 336,547 after de-duplication → 335,647 after test removal (316,981 delivered + 10,005 refunds + 8,661 cancelled). Delivered rows: 321,328 before, **316,981 after**.

## M2. Unit economics (since launch)
Net revenue = 22% × (GMV − discount) + delivery fee. Margin = net revenue − rider − ₹7 packaging − night store cost. Store cost is ₹2,300 × 896 store-nights (16 stores × 56 nights). Refunds are not deducted in the headline figure, following `cost_sheet.json`.

| Per order | Day | Night |
|---|---|---|
| GMV | ₹575.3 | ₹475.1 |
| Net revenue | ₹139.0 | ₹113.7 |
| Rider | ₹34.8 | ₹58.0 |
| Packaging | ₹7.0 | ₹7.0 |
| Store | — | ₹70.2 |
| **Margin** | **₹97.2** | **−₹21.5** |

| City | 00–04 | 04–11 | 11–17 | 17–22 | 22–24 |
|---|---|---|---|---|---|
| Bengaluru | −1.8 | 98.1 | 99.0 | 97.0 | 88.9 |
| Mumbai | −9.4 | 97.6 | 98.2 | 97.7 | 90.4 |
| Gurugram | −50.7 | 97.6 | 99.3 | 98.0 | 90.3 |
| Hyderabad | −52.1 | 97.0 | 97.9 | 98.0 | 91.4 |

## M3. The 12 questions
| # | Answer |
|---|---|
| 1 | 316,981 delivered orders |
| 2 | Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853 |
| 3 | 16.89% |
| 4 | Night ₹475.08; day ₹575.30 |
| 5 | Night 80.31%; day 66.58% |
| 6 | Night −₹21.52; day ₹97.17 |
| 7 | Hyderabad (−₹52.14) |
| 8 | 85.72% of 8,968 night customers |
| 9 | Night 2.72%; day 1.81% |
| 10 | 3,702 |
| 11 | 102,224 |
| 12 | Free 0.7467, control 0.6501; lift 14.85% |

Queries for every answer: [outputs/answers.md](outputs/answers.md).

## M4. Experiment readout
Intent-to-treat on all assigned users (control 20,902; free 21,098), including users with no orders.

**Randomisation:** sample ratio p=0.34, city mix p=0.49, pre-launch orders p=0.83, pre-launch GMV p=0.53, signup date p=0.021. The last is a mild imbalance (one of five checks); pre-launch behaviour is balanced.

| Since launch | Control | Free | Difference (95% CI) | p |
|---|---|---|---|---|
| Night conversion | 21.18% | 21.53% | +0.35 pts (−0.43 to 1.14) | 0.38 |
| Night orders/user | 0.650 | 0.747 | +0.097 (0.067 to 0.126) | <0.001 |
| Night AOV | ₹474.5 | ₹475.5 | +₹1.0 (−4.2 to 6.2) | 0.71 |
| Night margin/order, before store cost | ₹62.0 | ₹37.3 | −₹24.7 (−25.9 to −23.6) | <0.001 |
| Night margin/user, before store cost | ₹40.3 | ₹27.8 | −₹12.5 (−14.2 to −10.8) | <0.001 |
| Total margin/user, before store cost | ₹371.8 | ₹364.4 | −₹7.5 (−13.8 to −1.2) | 0.020 |
| Day orders/user | 3.42 | 3.45 | +0.03 (−0.03 to 0.09) | 0.28 |

With store cost spread per order, night margin is −₹8.4 (control) and −₹32.8 (free).

**Novelty effect**

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Lift in night orders/user | 37% | 27% | 12% | 14% | 10% | 13% | 7% | 0% |

The lift declines by about 4.3 points a week (linear fit, p=0.002). The 8-week average therefore overstates the lasting effect.

**Could this be wrong?** Week 8 is one week with a CI of about ±7.5%, so a small lasting lift is possible. Stores are shared by both groups, so the test cannot measure store-level effects.

## M5. Dashboard
Streamlit (`app.py`): filters for city, hour band, week and experiment group; drill-down city → store → hour.

## M7. AI judgment
- **Where AI helped:** Claude wrote the cleaning SQL, the experiment code, the dashboard and the first draft of this report.
- **How it was checked:** row counts reconcile from raw to clean; duplicate pairs have identical IST times after conversion; no refund is left without an original order; dashboard night margin (−₹21.5) matches the SQL.
- **Where it was wrong:** the first check joined refunds to orders on `order_id` as written and matched 0 of 10,128, because refund ids carry an `-R` suffix. A first full-row duplicate check also found only 1,133 of 3,702 duplicates.

## Bonus
- **Do night users order more by day?** No. Night converters placed 3.45 pre-launch orders vs 3.40 for others, and 3.44 vs 3.44 day orders since launch.
- **4-week night forecast:** about 3,570 orders a week (same-weekday average of the last 4 weeks; backtest error 3.7% on the final 2 weeks). It assumes current conditions, including free delivery for half of users.
