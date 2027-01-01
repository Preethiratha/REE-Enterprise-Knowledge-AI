-- ==============================================================================
-- AI-03 ENTERPRISE KNOWLEDGE AI — SYNTHETIC ANALYTICS SCHEMA FOR TEXT-TO-SQL
-- ==============================================================================
-- Completely isolated from public.* auth/workspace tables.

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS analytics.departments (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    budget NUMERIC(12, 2) NOT NULL,
    location TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.employees (
    id SERIAL PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department_id INTEGER NOT NULL REFERENCES analytics.departments(id),
    role TEXT NOT NULL,
    salary NUMERIC(10, 2) NOT NULL,
    hire_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.projects (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    department_id INTEGER NOT NULL REFERENCES analytics.departments(id),
    status TEXT NOT NULL CHECK (status IN ('planned', 'in_progress', 'completed', 'on_hold')),
    budget NUMERIC(12, 2) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE
);

CREATE TABLE IF NOT EXISTS analytics.customers (
    id SERIAL PRIMARY KEY,
    company_name TEXT NOT NULL,
    industry TEXT NOT NULL,
    region TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.sales (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES analytics.customers(id),
    project_id INTEGER REFERENCES analytics.projects(id),
    amount NUMERIC(12, 2) NOT NULL,
    sale_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.expenses (
    id SERIAL PRIMARY KEY,
    department_id INTEGER NOT NULL REFERENCES analytics.departments(id),
    category TEXT NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    expense_date DATE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS analytics.project_assignments (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES analytics.projects(id),
    employee_id INTEGER NOT NULL REFERENCES analytics.employees(id),
    allocation_percent INTEGER NOT NULL CHECK (allocation_percent BETWEEN 1 AND 100)
);

-- Read-only role for Text-to-SQL execution
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'analytics_readonly') THEN
        CREATE ROLE analytics_readonly NOLOGIN;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA analytics TO analytics_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO analytics_readonly;
REVOKE ALL ON SCHEMA public FROM analytics_readonly;
