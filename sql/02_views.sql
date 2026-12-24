-- Hourly/type/label cube: compact, additive facts for BI.
CREATE OR REPLACE VIEW v_fraud_cube AS
SELECT f.step, ((f.step-1)/24)+1 AS simulation_day, (f.step-1)%24 AS simulation_hour,
 t.transaction_type,f.is_fraud,f.is_flagged_fraud,COUNT(*) AS transaction_count,
 SUM(f.amount) AS transaction_amount
FROM fact_transactions f JOIN dim_transaction_type t USING(type_id)
GROUP BY 1,2,3,4,5,6;
CREATE OR REPLACE VIEW v_fraud_kpis AS
SELECT COUNT(*) AS total_transactions,SUM(amount) AS total_amount,
 SUM(is_fraud) AS fraud_transactions,SUM(amount*is_fraud) AS fraud_amount,
 ROUND(100.0*SUM(is_fraud)/NULLIF(COUNT(*),0),4) AS fraud_rate_pct,
 SUM(is_flagged_fraud) AS flagged_transactions,
 SUM(is_fraud*is_flagged_fraud) AS true_positive,
 SUM((1-is_fraud)*is_flagged_fraud) AS false_positive,
 SUM(is_fraud*(1-is_flagged_fraud)) AS false_negative
FROM fact_transactions;

