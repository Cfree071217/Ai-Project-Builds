"""
Variance analytics: SQL pull, price/volume/mix/cost bridge, segment driver detection,
and opex variance classification (timing, run-rate, one-time).

Sign convention: every gross-profit effect is reported as impact on gross profit
(positive = favorable). Opex variance = actual - budget (positive = unfavorable).
"""
import re, pathlib, sqlite3
import numpy as np
import pandas as pd

SQL_DIR = pathlib.Path(__file__).parent.parent / "sql"

# ---- materiality thresholds (documented, tunable)
GP_MIN_ABS = 40_000        # $ impact on gross profit in the month
GP_MIN_PCT = 0.04          # as share of the segment's budget gross profit
OPEX_MIN_ABS = 50_000      # $ in the month (current period test)
OPEX_MIN_PCT = 0.05        # share of category budget
OPEX_PERSIST_ABS = 40_000  # lower bar used to count prior months for run-rate detection
OPEX_PERSIST_PCT = 0.04
RUNRATE_MONTHS = 3
TIMING_TOLERANCE = 0.25    # forecast reversal must offset current variance within 25%
ONE_TIME_PRIOR_RATIO = 0.25


def load_queries():
    text = (SQL_DIR / "queries.sql").read_text()
    out = {}
    for block in re.split(r"-- name: ", text)[1:]:
        name, _, body = block.partition("\n")
        out[name.strip()] = body.strip().rstrip(";")
    return out


Q = load_queries()


def sales_df(con, p_from, p_to):
    df = pd.read_sql_query(Q["sales_period"], con, params={"p_from": p_from, "p_to": p_to})
    df["segment"] = df["product"] + "|" + df["region"]
    df["b_gp"] = df.b_units * (df.b_price - df.b_cost)
    df["a_gp"] = df.a_units * (df.a_price - df.a_cost)
    df["price_eff"] = (df.a_price - df.b_price) * df.a_units
    df["cost_eff"] = -(df.a_cost - df.b_cost) * df.a_units
    df["vol_eff"] = (df.a_units - df.b_units) * (df.b_price - df.b_cost)   # volume incl. mix, at budget unit margin
    return df


def bridge(df):
    """Budget GP -> volume -> mix -> price -> cost -> actual GP, summed over the periods in df."""
    vol = mix = 0.0
    for _, g in df.groupby("period"):
        ub, ua = g.b_units.sum(), g.a_units.sum()
        avg_margin = g.b_gp.sum() / ub
        v = (ua - ub) * avg_margin
        vol += v
        mix += g.vol_eff.sum() - v
    out = dict(budget_gp=df.b_gp.sum(), volume=vol, mix=mix, price=df.price_eff.sum(),
               cost=df.cost_eff.sum(), actual_gp=df.a_gp.sum())
    out["check"] = out["budget_gp"] + vol + mix + out["price"] + out["cost"] - out["actual_gp"]
    out["budget_rev"] = (df.b_units * df.b_price).sum()
    out["actual_rev"] = (df.a_units * df.a_price).sum()
    return out


EFFECTS = {"price": "price_eff", "volume": "vol_eff", "cost": "cost_eff"}


def gp_drivers(con, period):
    """Material segment-level gross profit drivers for `period`, with persistence and YTD context."""
    cur = sales_df(con, period, period)
    ytd = sales_df(con, 1, period)
    hist = sales_df(con, 1, period)
    drivers = []
    for seg, g in cur.groupby("segment"):
        row = g.iloc[0]
        for eff, col in EFFECTS.items():
            val = float(row[col])
            if abs(val) >= GP_MIN_ABS and abs(val) >= GP_MIN_PCT * row.b_gp:
                # persistence: consecutive prior months with same-sign material effect
                h = hist[hist.segment == seg].sort_values("period", ascending=False)
                n = 0
                for _, hr in h.iterrows():
                    hv = float(hr[col])
                    if np.sign(hv) == np.sign(val) and abs(hv) >= GP_MIN_ABS and abs(hv) >= GP_MIN_PCT * hr.b_gp:
                        n += 1
                    else:
                        break
                ytd_val = float(ytd[ytd.segment == seg][col].sum())
                drivers.append(dict(
                    level="gross_profit", line_item=seg.replace("|", " | "), key=seg, effect=eff,
                    amount=val, direction="favorable" if val > 0 else "unfavorable",
                    pct_of_budget_gp=val / row.b_gp, ytd=ytd_val, months_persisting=n,
                    b_units=float(row.b_units), a_units=float(row.a_units),
                    b_price=float(row.b_price), a_price=float(row.a_price),
                    b_cost=float(row.b_cost), a_cost=float(row.a_cost), period=period))
    drivers.sort(key=lambda d: -abs(d["amount"]))
    return drivers


def opex_items(con, period):
    cur = pd.read_sql_query(Q["opex_period"], con, params={"p_from": 1, "p_to": period})
    fc = pd.read_sql_query(Q["opex_forecast"], con, params={"after_period": period})
    items = []
    for cat, g in cur.groupby("category"):
        g = g.sort_values("period").copy()
        g["var"] = g.actual - g.budget
        now = g[g.period == period].iloc[0]
        var = float(now["var"])
        material = abs(var) >= OPEX_MIN_ABS and abs(var) >= OPEX_MIN_PCT * now.budget
        if not material:
            continue
        # --- classification
        f = fc[fc.category == cat]
        fvar = float((f.forecast - f.budget).sum()) if len(f) else 0.0
        prior = g[g.period < period].sort_values("period", ascending=False)
        n = 1
        for _, pr in prior.iterrows():
            if np.sign(pr["var"]) == np.sign(var) and abs(pr["var"]) >= OPEX_PERSIST_ABS and abs(pr["var"]) >= OPEX_PERSIST_PCT * pr.budget:
                n += 1
            else:
                break
        prior3 = prior.head(3)["var"].mean() if len(prior) else 0.0
        if abs(fvar + var) <= TIMING_TOLERANCE * abs(var) and np.sign(fvar) == -np.sign(var):
            cls = "timing"
        elif n >= RUNRATE_MONTHS:
            cls = "run_rate"
        elif abs(prior3) <= ONE_TIME_PRIOR_RATIO * abs(var):
            cls = "one_time"
        else:
            cls = "unclassified"
        items.append(dict(
            level="opex", line_item=cat, key=cat, effect=cls, amount=var,
            direction="unfavorable" if var > 0 else "favorable",
            budget=float(now.budget), actual=float(now.actual), pct_of_budget=var / float(now.budget),
            ytd=float(g["var"].sum()), months_persisting=n, next_period_reversal=fvar, period=period))
    items.sort(key=lambda d: -abs(d["amount"]))
    return items


def analyze(db_path, period):
    con = sqlite3.connect(db_path)
    try:
        cur = sales_df(con, period, period)
        ytd = sales_df(con, 1, period)
        return dict(period=period, bridge_month=bridge(cur), bridge_ytd=bridge(ytd),
                    gp_drivers=gp_drivers(con, period), opex_items=opex_items(con, period))
    finally:
        con.close()


if __name__ == "__main__":
    import sys, json
    r = analyze(sys.argv[1], int(sys.argv[2]))
    print(json.dumps({k: (v if k in ("period",) else v) for k, v in r.items()}, indent=1, default=float)[:4000])
