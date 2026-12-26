-- Q1 Delivered orders after cleaning
SELECT COUNT(*) FROM orders;
-- Q2 Net GMV by city since launch
SELECT city, ROUND(SUM(gmv - refund), 2) AS net_gmv FROM orders WHERE since_launch = 1 GROUP BY city ORDER BY net_gmv DESC;
-- Q3 Night share since launch (%)
SELECT ROUND(100.0 * AVG(is_night), 2) FROM orders WHERE since_launch = 1;
-- Q4 AOV (GMV), night and day
SELECT is_night, ROUND(AVG(gmv), 2) FROM orders WHERE since_launch = 1 GROUP BY is_night;
-- Q5 On-time %
SELECT is_night, ROUND(100.0 * AVG(delivered_minutes <= promised_minutes), 2) FROM orders WHERE since_launch = 1 GROUP BY is_night;
-- Q6 Contribution margin per order (cost sheet definition, refunds not deducted)
WITH m AS (
  SELECT o.is_night,
         0.22 * (o.gmv - o.discount) + o.delivery_fee - r.rider_cost_per_order - 7.0
         - CASE WHEN o.is_night = 1 THEN
             (SELECT COUNT(*) FROM stores WHERE night_enabled = 1) * 56 * 2300.0
             / (SELECT COUNT(*) FROM orders WHERE since_launch = 1 AND is_night = 1) ELSE 0 END AS cm
  FROM orders o JOIN rider r ON r.hour = CAST(strftime('%H', o.ist) AS INTEGER)
  WHERE o.since_launch = 1)
SELECT is_night, ROUND(AVG(cm), 2), ROUND(SUM(cm), 2) FROM m GROUP BY is_night;
-- Q7 Night contribution margin per order by city (most negative first)
SELECT city, ROUND(AVG(0.22 * (gmv - discount) + delivery_fee - 65.0)
       - (SELECT COUNT(*) FROM stores s WHERE s.city = o.city AND s.night_enabled = 1) * 56 * 2300.0 / COUNT(*), 2) AS cm
FROM orders o WHERE since_launch = 1 AND is_night = 1 GROUP BY city ORDER BY cm;
-- Q8 Night repeat rate (%)
SELECT ROUND(100.0 * AVG(n >= 2), 2) FROM (SELECT COUNT(*) AS n FROM orders WHERE since_launch = 1 AND is_night = 1 GROUP BY customer_id);
-- Q9 Refund rate (% of GMV)
SELECT is_night, ROUND(100.0 * SUM(refund) / SUM(gmv), 2) FROM orders WHERE since_launch = 1 GROUP BY is_night;
-- Q10 Duplicate rows removed (raw_orders = untouched orders.csv)
SELECT COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, status FROM raw_orders)) FROM raw_orders;
-- Q11 Raw rows stamped in UTC
SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user, by group, since launch
SELECT e.experiment_group, COUNT(o.order_id) AS night_orders, COUNT(DISTINCT e.customer_id) AS users,
       ROUND(1.0 * COUNT(o.order_id) / COUNT(DISTINCT e.customer_id), 4) AS per_user
FROM assignment e LEFT JOIN orders o ON o.customer_id = e.customer_id AND o.is_night = 1 AND o.since_launch = 1
GROUP BY e.experiment_group;
