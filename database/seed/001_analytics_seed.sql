-- ==============================================================================
-- AI-03 ENTERPRISE KNOWLEDGE AI — SYNTHETIC ANALYTICS SEED DATA (FICTIONAL)
-- ==============================================================================

INSERT INTO analytics.departments (name, budget, location) VALUES
('Engineering', 1800000.00, 'San Francisco'),
('Product Management', 750000.00, 'New York'),
('Enterprise Sales', 1100000.00, 'Chicago'),
('Human Resources', 420000.00, 'Austin'),
('Information Security', 680000.00, 'Seattle')
ON CONFLICT (name) DO NOTHING;

INSERT INTO analytics.employees (full_name, email, department_id, role, salary, hire_date) VALUES
('Aarav Sharma', 'aarav.sharma@fictional-corp.example', 1, 'Principal Architect', 185000.00, '2022-03-15'),
('Maya Lin', 'maya.lin@fictional-corp.example', 1, 'Senior ML Engineer', 172000.00, '2023-01-10'),
('Liam OConnor', 'liam.oconnor@fictional-corp.example', 2, 'Lead Product Manager', 158000.00, '2021-11-01'),
('Sofia Rodriguez', 'sofia.rodriguez@fictional-corp.example', 3, 'VP of Enterprise Sales', 195000.00, '2020-06-20'),
('Noah Kim', 'noah.kim@fictional-corp.example', 4, 'HR Operations Lead', 118000.00, '2022-08-05'),
('Elena Vance', 'elena.vance@fictional-corp.example', 5, 'CISO', 210000.00, '2021-02-14'),
('Marcus Thorne', 'marcus.thorne@fictional-corp.example', 1, 'Platform Engineer', 152000.00, '2024-02-01'),
('Priya Nair', 'priya.nair@fictional-corp.example', 5, 'Security Analyst', 135000.00, '2023-09-12')
ON CONFLICT (email) DO NOTHING;

INSERT INTO analytics.projects (name, department_id, status, budget, start_date, end_date) VALUES
('Project Atlas', 1, 'in_progress', 620000.00, '2025-01-15', NULL),
('Zero-Trust Rollout', 5, 'in_progress', 410000.00, '2025-03-01', NULL),
('Enterprise Portal v2', 2, 'completed', 290000.00, '2024-05-01', '2024-12-20'),
('Global CRM Migration', 3, 'planned', 350000.00, '2026-02-01', NULL);

INSERT INTO analytics.customers (company_name, industry, region) VALUES
('Northstar Logistics', 'Supply Chain', 'North America'),
('Helios Energy Group', 'Energy', 'Europe'),
('Vertex BioLabs', 'Healthcare', 'North America'),
('Pacific Retail Co', 'Retail', 'APAC');

INSERT INTO analytics.sales (customer_id, project_id, amount, sale_date) VALUES
(1, 1, 240000.00, '2025-02-10'),
(2, 2, 185000.00, '2025-03-18'),
(3, 3, 310000.00, '2025-04-05'),
(4, 1, 150000.00, '2025-04-22'),
(1, 2, 95000.00, '2025-05-14');

INSERT INTO analytics.expenses (department_id, category, amount, expense_date, description) VALUES
(1, 'Cloud Infrastructure', 48500.00, '2025-01-31', 'Managed Kubernetes and vector DB'),
(5, 'Security Audits', 32000.00, '2025-02-15', 'Annual penetration testing'),
(3, 'Travel & Conferences', 19400.00, '2025-03-10', 'Enterprise summit'),
(4, 'Training & Onboarding', 12800.00, '2025-03-25', 'New hire orientation');

INSERT INTO analytics.project_assignments (project_id, employee_id, allocation_percent) VALUES
(1, 1, 80),
(1, 2, 100),
(1, 7, 60),
(2, 6, 50),
(2, 8, 100),
(3, 3, 90);
