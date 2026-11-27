"""
Generate a synthetic company (Atlas Fluid Systems) with KNOWN injected variance drivers.
Writes SQLite. The ground_truth table is for evaluation only.
Reporting convention: FY2026, actuals through period 10 (October), forecast for 11 and 12.
"""
import sqlite3, pathlib
import numpy as np

SEED = 7
PRODUCTS = {"Valves": (480.0, 300.0, 9000), "Pumps": (1250.0, 860.0, 2600), "Controls": (760.0, 420.0, 5200)}
REGION_SHARE = {"North America": 0.45, "EMEA": 0.33, "APAC": 0.22}
SEASON = [0.92, 0.94, 1.00, 1.02, 1.03, 1.05, 0.96, 0.98, 1.04, 1.06, 1.07, 0.93]
LAST_ACTUAL = 10
OPEX_BUDGET = {"Sales Compensation": 0.90e6, "Marketing Programs": 0.55e6, "R&D": 1.30e6,
               "G&A": 0.85e6, "Facilities": 0.40e6, "Travel": 0.22e6}


def generate(db_path: str):
    rng = np.random.default_rng(SEED)
    p = pathlib.Path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        p.unlink()
    con = sqlite3.connect(db_path)
    schema = (pathlib.Path(__file__).parent.parent / "sql" / "schema.sql").read_text()
    con.executescript(schema)

    sales_rows = []
    for m in range(1, 13):
        for prod, (price, cost, base_units) in PRODUCTS.items():
            for reg, share in REGION_SHARE.items():
                b_units = base_units * share * SEASON[m - 1]
                sales_rows.append((m, prod, reg, "budget", b_units, price, cost))
                if m <= LAST_ACTUAL:
                    u = b_units * (1 + rng.normal(0, 0.012))
                    pr = price * (1 + rng.normal(0, 0.004))
                    co = cost * (1 + rng.normal(0, 0.004))
                    # ---- injected effects (months noted)
                    if prod == "Valves" and reg == "EMEA" and m >= 8:
                        pr = price * (1 - 0.07) * (1 + rng.normal(0, 0.002))   # discounting to defend share
                    if prod == "Pumps" and reg == "North America" and m >= 9:
                        u = b_units * 0.84 * (1 + rng.normal(0, 0.01))          # lost distributor
                    if prod == "Controls" and reg == "APAC" and m >= 8:
                        u = b_units * 1.22 * (1 + rng.normal(0, 0.01))          # design win
                    if prod == "Valves" and reg == "North America" and m >= 7:
                        co = cost * 1.08 * (1 + rng.normal(0, 0.002))           # steel and freight
                    sales_rows.append((m, prod, reg, "actual", u, pr, co))
    con.executemany("INSERT INTO fact_sales VALUES (?,?,?,?,?,?,?)", sales_rows)

    opex_rows = []
    for m in range(1, 13):
        for cat, base in OPEX_BUDGET.items():
            b = base
            if cat == "Marketing Programs" and m == 10:
                b = base + 0.60e6                      # campaign budgeted in October
            opex_rows.append((m, cat, "budget", b))
            if m <= LAST_ACTUAL:
                a = b * (1 + rng.normal(0, 0.015))
                if cat == "Marketing Programs" and m == 10:
                    a = base * (1 + rng.normal(0, 0.015))   # campaign slipped to November
                if cat == "R&D" and m >= 6:
                    a = b * 1.06 * (1 + rng.normal(0, 0.005))   # contractor overspend, persistent
                if cat == "G&A" and m == 10:
                    a = b + 0.62e6                          # one-time legal settlement
                if cat == "Sales Compensation" and m >= 8:
                    a = b * 1.08 * (1 + rng.normal(0, 0.005))   # commissions on over-attainment
                opex_rows.append((m, cat, "actual", a))
            else:
                f = b
                if cat == "Marketing Programs" and m == 11:
                    f = b + 0.60e6                       # campaign lands in November
                opex_rows.append((m, cat, "forecast", f))
    con.executemany("INSERT INTO fact_opex VALUES (?,?,?,?)", opex_rows)

    truth = [
        ("GT1", "gross_profit", "Valves|EMEA", "price", "U", "Discounting to defend share from month 8"),
        ("GT2", "gross_profit", "Pumps|North America", "volume", "U", "Lost distributor from month 9"),
        ("GT3", "gross_profit", "Controls|APAC", "volume", "F", "Design win from month 8"),
        ("GT4", "gross_profit", "Valves|North America", "cost", "U", "Steel and freight cost from month 7"),
        ("GT5", "opex", "Marketing Programs", "timing", "F", "October campaign slipped to November"),
        ("GT6", "opex", "R&D", "run_rate", "U", "Contractor overspend from month 6"),
        ("GT7", "opex", "G&A", "one_time", "U", "Legal settlement in October"),
        ("GT8", "opex", "Sales Compensation", "run_rate", "U", "Commissions on over-attainment from month 8"),
    ]
    con.executemany("INSERT INTO ground_truth VALUES (?,?,?,?,?,?)", truth)
    con.commit()
    con.close()
    return db_path


if __name__ == "__main__":
    import sys
    print(generate(sys.argv[1] if len(sys.argv) > 1 else "outputs/atlas.db"))
