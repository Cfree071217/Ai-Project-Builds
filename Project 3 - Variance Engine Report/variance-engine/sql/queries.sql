-- name: sales_period
-- Budget and actual side by side for a period range at product x region grain.
SELECT b.period, b.product, b.region,
       b.units AS b_units, a.units AS a_units,
       b.unit_price AS b_price, a.unit_price AS a_price,
       b.unit_cost  AS b_cost,  a.unit_cost  AS a_cost
FROM fact_sales b
JOIN fact_sales a
  ON a.period = b.period AND a.product = b.product AND a.region = b.region
WHERE b.scenario = 'budget' AND a.scenario = 'actual'
  AND b.period BETWEEN :p_from AND :p_to
ORDER BY b.period, b.product, b.region;

-- name: opex_period
SELECT b.period, b.category, b.amount AS budget, a.amount AS actual
FROM fact_opex b
JOIN fact_opex a ON a.period = b.period AND a.category = b.category
WHERE b.scenario = 'budget' AND a.scenario = 'actual'
  AND b.period BETWEEN :p_from AND :p_to
ORDER BY b.period, b.category;

-- name: opex_forecast
SELECT f.period, f.category, f.amount AS forecast, b.amount AS budget
FROM fact_opex f
JOIN fact_opex b ON b.period = f.period AND b.category = f.category AND b.scenario = 'budget'
WHERE f.scenario = 'forecast' AND f.period > :after_period
ORDER BY f.period, f.category;
