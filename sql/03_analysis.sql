-- 1. Executive summary
SELECT * FROM v_fraud_kpis;
-- 2. Transaction type risk and value
SELECT transaction_type,SUM(transaction_count) AS transactions,
 SUM(transaction_count*is_fraud) AS fraud_transactions,
 ROUND(100*SUM(transaction_count*is_fraud)/NULLIF(SUM(transaction_count),0),4) AS rate_pct,
 SUM(transaction_amount*is_fraud) AS fraud_amount
FROM v_fraud_cube GROUP BY 1 ORDER BY rate_pct DESC;
-- 3. Daily trend with previous-day change (percentage points)
WITH daily AS (
 SELECT simulation_day,SUM(transaction_count) AS transactions,
 SUM(transaction_count*is_fraud) AS fraud_transactions,
 ROUND(100*SUM(transaction_count*is_fraud)/NULLIF(SUM(transaction_count),0),4) AS rate_pct
 FROM v_fraud_cube GROUP BY 1)
SELECT *,rate_pct-LAG(rate_pct) OVER(ORDER BY simulation_day) AS rate_change_pp FROM daily ORDER BY simulation_day;
-- 4. Hour-of-day pattern
SELECT simulation_hour,SUM(transaction_count) AS transactions,
 SUM(transaction_count*is_fraud) AS fraud_transactions,
 ROUND(100*SUM(transaction_count*is_fraud)/NULLIF(SUM(transaction_count),0),4) AS rate_pct
FROM v_fraud_cube GROUP BY 1 ORDER BY 1;
-- 5. Amount segmentation, counts and labeled fraud value
WITH bands AS (SELECT CASE WHEN amount<1000 THEN '<1K' WHEN amount<10000 THEN '1K-10K'
 WHEN amount<100000 THEN '10K-100K' ELSE '100K+' END AS amount_band, amount,is_fraud FROM fact_transactions)
SELECT amount_band,COUNT(*) AS transactions,SUM(is_fraud) AS fraud_transactions,
 SUM(amount*is_fraud) AS fraud_amount FROM bands GROUP BY 1 ORDER BY fraud_amount DESC;
-- 6. Existing simulated flag performance
SELECT true_positive,false_positive,false_negative,
 ROUND(100.0*true_positive/NULLIF(true_positive+false_positive,0),2) AS precision_pct,
 ROUND(100.0*true_positive/NULLIF(true_positive+false_negative,0),2) AS recall_pct
FROM v_fraud_kpis;
-- 7. Ranked daily type risk, minimum 100 transactions
WITH grouped AS (SELECT simulation_day,transaction_type,SUM(transaction_count) AS tx,
 ROUND(100*SUM(transaction_count*is_fraud)/NULLIF(SUM(transaction_count),0),4) AS fraud_rate
 FROM v_fraud_cube GROUP BY 1,2 HAVING SUM(transaction_count)>=100)
SELECT *,DENSE_RANK() OVER(PARTITION BY simulation_day ORDER BY fraud_rate DESC) AS risk_rank
FROM grouped ORDER BY simulation_day,risk_rank;
-- 8. High-value labeled fraud sample for analyst review
SELECT f.transaction_id,f.step,t.transaction_type,f.amount,f.is_flagged_fraud
FROM fact_transactions f JOIN dim_transaction_type t USING(type_id)
WHERE f.is_fraud=1 ORDER BY amount DESC,transaction_id LIMIT 100;

