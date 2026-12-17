-- Schéma PostgreSQL de la table customers.

CREATE TABLE IF NOT EXISTS customers (
    customer_id      VARCHAR(20)   PRIMARY KEY,
    age              INTEGER       NOT NULL CHECK (age >= 0),
    tenure_months    INTEGER       NOT NULL CHECK (tenure_months >= 0),
    monthly_charges  NUMERIC(10,2) NOT NULL CHECK (monthly_charges >= 0),
    contract_type    VARCHAR(32)   NOT NULL,
    support_calls    INTEGER       NOT NULL CHECK (support_calls >= 0),
    churn            SMALLINT      NOT NULL CHECK (churn IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_customers_churn ON customers (churn);