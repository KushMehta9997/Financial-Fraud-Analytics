-- Run only in a dedicated financial_fraud_analytics database.
CREATE TABLE IF NOT EXISTS dim_transaction_type (
 type_id SMALLSERIAL PRIMARY KEY, transaction_type VARCHAR(20) NOT NULL UNIQUE);
INSERT INTO dim_transaction_type(transaction_type) VALUES
 ('CASH-IN'),('CASH-OUT'),('DEBIT'),('PAYMENT'),('TRANSFER') ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS fact_transactions (
 transaction_id BIGINT PRIMARY KEY, step SMALLINT NOT NULL CHECK(step BETWEEN 1 AND 744),
 type_id SMALLINT NOT NULL REFERENCES dim_transaction_type(type_id),
 amount NUMERIC(15,2) NOT NULL CHECK(amount>=0),
 is_fraud SMALLINT NOT NULL CHECK(is_fraud IN(0,1)),
 is_flagged_fraud SMALLINT NOT NULL CHECK(is_flagged_fraud IN(0,1)));

