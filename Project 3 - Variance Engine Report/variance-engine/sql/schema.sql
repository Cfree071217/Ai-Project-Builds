-- Variance engine schema (SQLite). All data is synthetic.
DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS fact_opex;
DROP TABLE IF EXISTS ground_truth;

-- One row per period, product, region, scenario ('budget' or 'actual')
CREATE TABLE fact_sales (
    period      INTEGER NOT NULL,   -- fiscal month 1..12
    product     TEXT    NOT NULL,
    region      TEXT    NOT NULL,
    scenario    TEXT    NOT NULL CHECK (scenario IN ('budget','actual')),
    units       REAL    NOT NULL,
    unit_price  REAL    NOT NULL,   -- net selling price per unit
    unit_cost   REAL    NOT NULL,   -- cost of goods per unit
    PRIMARY KEY (period, product, region, scenario)
);

-- Operating expense by category. 'forecast' rows exist only for future periods.
CREATE TABLE fact_opex (
    period      INTEGER NOT NULL,
    category    TEXT    NOT NULL,
    scenario    TEXT    NOT NULL CHECK (scenario IN ('budget','actual','forecast')),
    amount      REAL    NOT NULL,
    PRIMARY KEY (period, category, scenario)
);

-- Injected effects used ONLY by evaluate.py. The engine never reads this table.
CREATE TABLE ground_truth (
    item_id     TEXT PRIMARY KEY,
    level       TEXT,   -- 'gross_profit' or 'opex'
    line_item   TEXT,   -- 'Valves|EMEA' or 'Marketing Programs'
    effect      TEXT,   -- price, volume, cost, timing, run_rate, one_time
    direction   TEXT,   -- F or U
    note        TEXT
);
