# Investment Committee Memo: FY Capital Plan and In-Flight Cost Outlook

**Basis:** Synthetic data. All figures in $ millions. Source model: `Project1_Capital_Portfolio_EAC_Model.xlsx`.

## Recommendation

1. **Fund five projects totaling $50.4M** of the $55.0M cap: Clean Room Capacity Add (C08), Additive Manufacturing Center (C12), Automated Fastener Cell (C01), Composite Layup Line Upgrade (C02), and Warehouse Robotics (C06). Combined risk-adjusted NPV is **$30.5M**, a profitability index of 0.60 per dollar invested.
2. **Do not fund** Network Segmentation and Cyber (C10) or Employee Facility Modernization (C11) on return grounds. Both have negative risk-adjusted NPV and IRR below the 12% hurdle. If C10 is a security or compliance requirement, take it as a mandatory item outside the return ranking and fund it from the $4.6M remaining plus a trade-off.
3. **Revisit the in-flight reserve now** (see below). The current $3.0M reserve covers roughly the 68th percentile outcome, not the 80th.

## Why this portfolio

- Five of the twelve requests clear the hurdle and fit the cap in profitability-index order. Five more pass the hurdle but do not fit: Hypersonic Test Facility Expansion (C07, $22.0M, risk-adjusted NPV $6.8M), Solar and Storage (C05), Legacy Machining Replacement (C09), Test Range Instrumentation (C03), and ERP Module Rollout (C04). Together they leave **$12.3M of positive risk-adjusted NPV unfunded**. That is the cost of the cap and the number to take to the capital allocation discussion if there is any flexibility.
- C07 is the largest single request and the highest risk (score 5, discounted at 13%). It adds value on paper but ranks sixth on profitability index and would consume 40% of the budget alone. I would stage it: fund a scoping phase and revisit when budget or risk data improves.
- **Check against the optimum:** a brute-force search over all subsets of passing projects confirms the sequential rule found the NPV-maximizing set under the cap (same five projects, $30.46M). That will not always hold; the check is built into `simulate.py` so it is rerun whenever inputs change.

## Risk on the funded portfolio

10,000 simulations with correlated benefit shortfalls and capex overruns:

| Metric | Result |
|---|---|
| Deterministic risk-adjusted NPV | $30.5M |
| P10 / P50 / P90 NPV | $12.9M / $27.3M / $44.8M |
| Probability portfolio NPV is negative | 0.5% |

The portfolio is resilient. The median is below the deterministic value because capex overruns are skewed upward and benefits are volatile; that gap (about $3M) is the honest haircut to the point estimate.

## In-flight projects: cost at completion

- Total BAC is **$42.5M**, actual cost to date $25.7M, portfolio CPI **0.94**, SPI **0.92**.
- Deterministic EAC on the CPI method is **$44.6M**, a projected overrun of **$2.1M** (4.9%). That sits inside the $3.0M reserve, with $0.9M of cushion.
- Simulation says the cushion is thin: P50 EAC is $44.4M, **P80 is $46.4M**, and there is a **32% probability** that EAC exceeds BAC plus reserve. Holding reserve to 80% confidence would take **$3.9M**, about $0.9M more than today.
- Two projects drive the risk: **Paint Line Retrofit (E04, CPI 0.85, projected 18% overrun)** and **Avionics Test Bench (E02, CPI 0.89, 13% overrun)**. Plant Electrical Upgrade (E03) is the offset, running favorable at CPI 1.11 but with SPI of 0.88, so its savings could reverse if recovery spending is needed to catch up the schedule.

## Actions requested

1. Approve the five-project funding list above.
2. Direct project owners for E04 and E02 to present a recovery plan with revised ETC before the next review.
3. Decide whether to raise reserve toward the P80 level or accept a roughly one-in-three chance of exceeding it.

## Method limits to know

Straight-line depreciation, no working capital, no terminal value beyond salvage, benefits are point estimates, and simulation volatilities are judgmental, not calibrated to history. Rankings are sensitive to the discount rate and risk premiums; the Assumptions sheet lets you test that.
