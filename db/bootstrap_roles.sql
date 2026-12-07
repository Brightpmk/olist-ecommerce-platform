\set ON_ERROR_STOP on
\getenv warehouse_password WAREHOUSE_DB_PASSWORD
\getenv analytics_password ANALYTICS_DB_PASSWORD

BEGIN;

SELECT 'CREATE ROLE olist_warehouse'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'olist_warehouse')
\gexec
SELECT 'CREATE ROLE olist_analytics'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'olist_analytics')
\gexec

DO $$
BEGIN
    IF EXISTS (
        SELECT FROM pg_auth_members AS membership
        JOIN pg_roles AS member_role ON member_role.oid = membership.member
        WHERE member_role.rolname IN ('olist_warehouse', 'olist_analytics')
    ) THEN
        RAISE EXCEPTION 'Olist service roles must have no role memberships';
    END IF;
END
$$;

ALTER ROLE olist_warehouse LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS
    PASSWORD :'warehouse_password';
ALTER ROLE olist_analytics LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS
    PASSWORD :'analytics_password';
ALTER ROLE olist_analytics SET default_transaction_read_only TO on;
ALTER ROLE olist_analytics SET statement_timeout TO '5s';
ALTER ROLE olist_analytics SET search_path TO pg_catalog, public;

REVOKE ALL ON DATABASE :"DBNAME" FROM PUBLIC, olist_analytics;
GRANT CONNECT ON DATABASE :"DBNAME" TO olist_warehouse, olist_analytics;
REVOKE ALL ON SCHEMA public FROM PUBLIC, olist_analytics;
GRANT USAGE, CREATE ON SCHEMA public TO olist_warehouse;
GRANT USAGE ON SCHEMA public TO olist_analytics;

CREATE SCHEMA IF NOT EXISTS staging AUTHORIZATION olist_warehouse;
ALTER SCHEMA staging OWNER TO olist_warehouse;
REVOKE ALL ON SCHEMA staging FROM PUBLIC, olist_analytics;

\ir schema.sql

-- Transfer only project relations when migrating a Phase 1 warehouse.
SELECT format(
    'ALTER %s %I.%I OWNER TO olist_warehouse',
    CASE WHEN c.relkind = 'v' THEN 'VIEW' ELSE 'TABLE' END,
    n.nspname, c.relname
)
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE (n.nspname = 'public' AND c.relkind = 'r' AND c.relname IN (
    'customers', 'orders', 'order_items', 'order_payments', 'order_reviews',
    'products', 'sellers', 'product_category_translation', 'warehouse_refresh',
    'fact_orders', 'fact_sales', 'dim_customers', 'dim_products', 'dim_sellers', 'dim_date'
))
OR (n.nspname = 'staging' AND c.relkind = 'v' AND c.relname IN (
    'stg_customers', 'stg_orders', 'stg_order_items', 'stg_order_payments',
    'stg_order_reviews', 'stg_products', 'stg_sellers', 'stg_product_category_translation'
))
\gexec

REVOKE ALL ON ALL TABLES IN SCHEMA public, staging FROM PUBLIC, olist_analytics;
ALTER DEFAULT PRIVILEGES FOR ROLE olist_warehouse REVOKE ALL ON TABLES FROM PUBLIC, olist_analytics;
GRANT SELECT ON public.warehouse_refresh TO olist_analytics;

-- The Phase 1 reader had direct grants and a separate login. Remove project access.
SELECT format('REVOKE ALL ON DATABASE %I FROM app_analytics_user', :'DBNAME')
WHERE EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_analytics_user')
\gexec
SELECT command
FROM (VALUES
    ('REVOKE ALL ON SCHEMA public, staging FROM app_analytics_user'),
    ('REVOKE ALL ON ALL TABLES IN SCHEMA public, staging FROM app_analytics_user')
) AS legacy(command)
WHERE EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_analytics_user')
\gexec

-- A migrated warehouse becomes ready after the first successful build as the writer.
UPDATE public.warehouse_refresh
SET state = 'waiting', updated_at = now()
WHERE singleton;

COMMIT;
