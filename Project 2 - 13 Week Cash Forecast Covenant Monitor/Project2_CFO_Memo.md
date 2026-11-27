# CFO Liquidity Memo: Week of November 2, 2026

**Company:** Northwind Industrial Components (fictional). **Data:** synthetic. $ millions.
**Source:** `Project2_13Week_Cash_Forecast_Covenant_Monitor.xlsx`

## Bottom line

We are comfortably inside the minimum-liquidity covenant ($35.0M) in the plan and in a moderate downside. We would **breach it from week 9 (week of December 28) in a severe demand shock** unless we act early. Management levers are enough to hold the covenant in that case, but only if we start by roughly week 4, because the problem arrives in the weeks when quarter-end debt service and the tax payment land.

## What the four scenarios show

| | Base | Downside | Severe | Severe with levers |
|---|---|---|---|---|
| Minimum liquidity | $54.9M | $48.4M | $32.5M | $42.1M |
| Minimum headroom over covenant | $19.9M | $13.4M | ($2.5M) | $7.1M |
| First breach week | None | None | Week 9 | None |
| Weeks in breach / on watch | 0 / 0 | 0 / 0 | 4 / 5 | 0 / 3 |
| Peak revolver balance | $18.7M | $29.7M | $46.3M | $35.5M |

Scenario definitions: **Downside** is sales 8% below plan with customers paying one week late. **Severe** is sales 20% below plan, a two-week payment slip, 12% of existing receivables not collected in the window, suppliers tightening terms by one week, and the lender lowering the advance rate from 85% to 80%. **Severe with levers** adds deferring half of capex, cutting discretionary SG&A by 15%, and restoring supplier terms.

## Why week 9 is the pinch point

- Week 7 carries the $3.2M estimated tax payment and week 9 carries the $3.9M term loan payment, both on top of a seasonal sales dip in weeks 5 to 8 that reaches collections about five weeks later.
- In the severe case, the revolver is drawn from $22M to $46M by week 13 as the cash sweep funds the gap, and liquidity (cash plus availability) falls with it. A shrinking receivables base also reduces borrowing base, so availability falls while the draw rises. That double effect is why the covenant is breached even though total commitments ($75M) are not exhausted.
- Total liquidity is a better early-warning measure than cash or revolver balance alone, because the sweep keeps cash flat at $25M and hides the deterioration.

## What I would do this week

1. **Set triggers, not just a forecast.** Agree that two consecutive weeks of liquidity headroom below $10M (the watch buffer) starts the mitigation playbook. In the severe case headroom first drops below $10M in week 5, so the trigger trips in week 6, three weeks before the breach.
2. **Pre-clear the levers.** Capex deferral of 50% and a 15% cut in discretionary SG&A are worth about $12M of cumulative cash over the window (cumulative net cash flow of negative $18.1M versus negative $30.3M). Identify which projects and which spend lines, and who approves.
3. **Open the lender conversation on borrowing base early.** The advance rate and eligibility definitions matter as much as the commitment. Confirm now what happens to eligibility on receivables past 60 days.
4. **Collections push on the 31 to 90 day buckets** ($9.0M combined). Each week of customer payment slip costs roughly one week of receipts.
5. **Talk to the top suppliers before they talk to us.** A one-week tightening of terms is a one-time cash cost of about $4M to $5M in the severe case.

## What this model does not do

It uses one aggregate customer collection curve, a fixed ineligible-receivables amount, and purchases that move with sales. It tests the covenant weekly, which is more conservative than a typical monthly test. A real implementation would replace the Inputs sheet with customer-level AR aging and open AP from the ERP, and would reconcile week 1 to actual bank balances before use.
