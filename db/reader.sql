-- Privileges of the cafe_reader role, used by the SQL tools of the agent.
-- The role itself is created by `reader-setup` (src/demo_ia_locale/reader.py),
-- which then runs this file.
--
-- The data reload of demo-donnees drops and recreates the tables, which
-- removes these privileges: run `reader-setup` again after a reload.

-- Read-only access to the sales, the reference tables, the rejected lines and
-- the dashboard views; nothing else (no operation logs, no application
-- tables). Without any write privilege, the role cannot change the data even
-- outside a read-only transaction.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM cafe_reader;
GRANT USAGE ON SCHEMA public TO cafe_reader;
GRANT SELECT ON sales, sales_rejects, menu_items, payment_methods, locations
    TO cafe_reader;
GRANT SELECT ON sales_kpis, sales_by_month, sales_by_item,
    sales_by_payment_method, sales_by_location TO cafe_reader;

-- Defaults of every session of the role: read-only transactions, and a
-- query that runs too long is cancelled.
ALTER ROLE cafe_reader SET default_transaction_read_only = on;
ALTER ROLE cafe_reader SET statement_timeout = '5s';
ALTER ROLE cafe_reader SET idle_in_transaction_session_timeout = '10s';
ALTER ROLE cafe_reader CONNECTION LIMIT 5;
