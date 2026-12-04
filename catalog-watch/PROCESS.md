# Catalog Watch: launch process

Combines the CaktoCast #24 SOP (direct response, lean team, AI ops) with the
Catalog Watch research log. Each gate must pass before spending on the next.
Numbers marked *(assumption)* are my estimates, not measured or from the interview.
Interview figures (40% upsell, 65% retention, 20% daily budget steps, 2-3 day
test window) are reference points to test, not targets.

## Where the SOP is adapted
| SOP default | Catalog Watch | Why |
|---|---|---|
| Lifetime access front-end | Paid one-off audit, then monthly plan | The value is continuous polling; lifetime access means paying API/email costs forever |
| Consumer app, Pix, Cakto, Brazil | B2B sellers, Stripe, USD | Buyers are Printify sellers |
| Meta carousels first | Communities + free audit first, ads only after Gate 4 | Reach is in Sellers Club, r/printondemand, Etsy POD groups |
| WhatsApp / AI-team upsells | Etsy/Shopify sync, auto provider swap | Matches the pain; both are currently out of MVP scope |

## Gate 0: Technical feasibility (days 1-2)
- `node scripts/check-stock.js` with a live token. Exit 1 = stop.
- `node scripts/watch.js` on a schedule for several days; confirm it reports real changes.
- Also record: API rate limits vs hourly checks across ~2,000 listings. **Pass:** field present, a real change observed, hourly polling fits the limits.

## Gate 1: Problem scorecard (SOP 2.3)
Weights: frequency 20, intensity 20, willingness to pay 25, gap 15, MVP ease 10, recurring 10. Thresholds: 75+ build, 60-74 research more, <60 reject.

Provisional scores *(my assumption, update after Gate 2)*: frequency 3, intensity 4, WTP 3, gap 4, ease 4, recurring 4 = **71/100 -> research more**. Gates 0 and 2 are that research.

## Gate 2: Free audit with 10 sellers (SOP 2.1 + 2.4)
- Send the audit message (own words, per the SOP's human-first copy rule).
- Record per seller: listings checked, affected variants, whether they had already noticed, whether they would pay.
- Ask behaviour questions (what have you paid for, what happened last peak), not "would you use this".
- **Pass:** >=3 of 10 shops have an affected listing AND >=2 say they would pay or pre-order.

## Gate 3: Pre-sale (SOP 2.4)
One-page text sales letter, price stated, founding-customer checkout (refundable). Count purchases, not signups. Structure: headline (pain), agitation (cancelled orders), demo (real audit output), offer, objections, guarantee, CTA.

## Gate 4: Build to paid MVP (SOP 3)
One utility only: scheduled check, diff, one email, disable button. Build order: token connect, sync, diff job, email, disable action, Stripe, QA.
QA checklist: token stored encrypted; read-only by default; disable action confirmed per click; unauthenticated users blocked; polling respects rate limits; privacy policy and refund terms published; backups on.
Feedback loop: founding-customer group; classify requests as critical bug / repeated pain / high-value / isolated / reject.

## Gate 5: Paid acquisition (SOP 4-6), only after 10+ paying customers
- **Break-even CAC first.** Illustrative: $15/mo, ~$0.75 payment cost, ~$0.50 infra/email, contribution ~$13.75/mo *(assumption)*. At 6 months retention *(assumption)* contribution LTV is ~$82, so CAC must stay well under that. Replace with measured numbers.
- Tracking before spend: pixel, server-side purchase event, UTMs, purchase = completed payment only.
- Tests: 1 campaign, ~10 ad sets, 1 creative each, each a different hypothesis (missed holiday orders, cancelled-order cost, time saved). Read after 2-3 days but stop at once for broken checkout, false claims or runaway spend.
- Scale only on contribution, not ROAS: increase gradually (e.g. <=20%/day after 3 profitable days) and watch marginal CAC.
- Rewrite hooks when CTR falls or CPC/frequency rise; do not clone failed ads.

## Gate 6: Retention and expansion (SOP 7-8)
Activation = first successful sync + first alert received. Track D7/D30/D60 by cohort, churn, refund rate, take rate of Etsy/Shopify sync. Seasonal risk: sellers may churn after peak, so measure cohorts across a non-peak month. Run warm-list launches before Black Friday/peak, measured incrementally.

## Operating cadence
- **Daily:** polling job health, alerts sent, API errors, checkout failures, support replies, ad spend/CAC (once ads run).
- **Weekly (60 min):** revenue/contribution, funnel, feedback, roadmap; three priorities with owner, target, deadline.
- **Monthly:** contribution, cash runway, retention cohorts; expand, optimise or cut.
- **Alerts:** polling failure, rate-limit errors, email bounce spike, refund spike, CAC above contribution, payment failures.

## KPIs to run the business
Contribution CAC, 60-day customer contribution, retention. Supporting: activation rate, checkout conversion, refund rate, cost per active shop (API + email).

## Risks specific to this product
1. Printify ships reliable alerts/Etsy sync, removing the gap.
2. Sellers will not pay monthly for a problem that bites a few times a year.
3. API rate limits make hourly checks impossible at 2,000 listings.
4. Platform dependency: Printify API changes (including the Printify/Printful merger risk).
5. Storing seller tokens and an action that edits live listings: security and liability. Keep read-only until trust is earned. Check privacy obligations for sellers' region (LGPD/GDPR/CCPA).

## AI-assisted ops (later, not now)
After Gate 5: connect payments, Supabase and ad data to Claude with read-only access and a daily report that separates verified from estimated metrics and never invents missing data. Budget changes, refunds and data edits need explicit human approval.
