
-- =========================================================
-- POWERBILL INDIA
-- MASTER DATA SEED SCRIPT
-- Version: 1.0
-- PostgreSQL
-- =========================================================

BEGIN;

-- =========================================================
-- 1. INDIAN STATES AND UNION TERRITORIES
-- =========================================================

INSERT INTO states (name, code, region_type, active)
VALUES
('Andhra Pradesh', 'AP', 'STATE', TRUE),
('Arunachal Pradesh', 'AR', 'STATE', TRUE),
('Assam', 'AS', 'STATE', TRUE),
('Bihar', 'BR', 'STATE', TRUE),
('Chhattisgarh', 'CG', 'STATE', TRUE),
('Goa', 'GA', 'STATE', TRUE),
('Gujarat', 'GJ', 'STATE', TRUE),
('Haryana', 'HR', 'STATE', TRUE),
('Himachal Pradesh', 'HP', 'STATE', TRUE),
('Jharkhand', 'JH', 'STATE', TRUE),
('Karnataka', 'KA', 'STATE', TRUE),
('Kerala', 'KL', 'STATE', TRUE),
('Madhya Pradesh', 'MP', 'STATE', TRUE),
('Maharashtra', 'MH', 'STATE', TRUE),
('Manipur', 'MN', 'STATE', TRUE),
('Meghalaya', 'ML', 'STATE', TRUE),
('Mizoram', 'MZ', 'STATE', TRUE),
('Nagaland', 'NL', 'STATE', TRUE),
('Odisha', 'OD', 'STATE', TRUE),
('Punjab', 'PB', 'STATE', TRUE),
('Rajasthan', 'RJ', 'STATE', TRUE),
('Sikkim', 'SK', 'STATE', TRUE),
('Tamil Nadu', 'TN', 'STATE', TRUE),
('Telangana', 'TS', 'STATE', TRUE),
('Tripura', 'TR', 'STATE', TRUE),
('Uttar Pradesh', 'UP', 'STATE', TRUE),
('Uttarakhand', 'UK', 'STATE', TRUE),
('West Bengal', 'WB', 'STATE', TRUE),

('Andaman and Nicobar Islands', 'AN', 'UT', TRUE),
('Chandigarh', 'CH', 'UT', TRUE),
('Dadra and Nagar Haveli and Daman and Diu', 'DN', 'UT', TRUE),
('Delhi', 'DL', 'UT', TRUE),
('Jammu and Kashmir', 'JK', 'UT', TRUE),
('Ladakh', 'LA', 'UT', TRUE),
('Lakshadweep', 'LD', 'UT', TRUE),
('Puducherry', 'PY', 'UT', TRUE)

ON CONFLICT (code) DO NOTHING;


-- =========================================================
-- 2. CONSUMER CATEGORIES
-- =========================================================

INSERT INTO consumer_categories (name, code, description, active)
VALUES

('Domestic / Residential',
 'DOMESTIC',
 'Residential household electricity connections.',
 TRUE),

('Kutir Jyoti / Lifeline',
 'KUTIR_JYOTI',
 'Eligible low-consumption household connections.',
 TRUE),

('Commercial / General Purpose',
 'COMMERCIAL',
 'Commercial establishments and general-purpose connections.',
 TRUE),

('Small Industry',
 'SMALL_INDUSTRY',
 'Small industrial electricity connections.',
 TRUE),

('Medium Industry',
 'MEDIUM_INDUSTRY',
 'Medium industrial electricity connections.',
 TRUE),

('Large Industry',
 'LARGE_INDUSTRY',
 'Large industrial electricity connections.',
 TRUE),

('Agriculture / Irrigation',
 'AGRICULTURE',
 'Agricultural and irrigation pumping connections.',
 TRUE),

('Allied Agriculture',
 'ALLIED_AGRICULTURE',
 'Allied agricultural and agro-industrial connections.',
 TRUE),

('EV Charging',
 'EV_CHARGING',
 'Electric vehicle charging stations.',
 TRUE),

('Public Lighting',
 'PUBLIC_LIGHTING',
 'Public street and road lighting.',
 TRUE),

('Public Water Works',
 'PUBLIC_WATER',
 'Public water supply and pumping facilities.',
 TRUE),

('Institutional / Educational',
 'INSTITUTIONAL',
 'Educational and institutional establishments.',
 TRUE),

('Government',
 'GOVERNMENT',
 'Government department electricity connections.',
 TRUE),

('Temporary Supply',
 'TEMPORARY',
 'Temporary electricity supply connections.',
 TRUE),

('Other Special Category',
 'SPECIAL',
 'Other special tariff categories as approved by DISCOMs.',
 TRUE)

ON CONFLICT (code) DO NOTHING;


-- =========================================================
-- 3. ODISHA DISCOM DIRECTORY
-- =========================================================

-- These are initial directory records.
-- Verify current official company details and integration
-- eligibility before enabling live services.

INSERT INTO discoms (
    state_id,
    name,
    code,
    description,
    discom_type,
    official_website,
    consumer_portal_url,
    integration_status,
    active
)
SELECT
    s.id,
    d.name,
    d.code,
    d.description,
    'DISTRIBUTION',
    d.official_website,
    d.consumer_portal_url,
    'NOT_CONFIGURED',
    TRUE
FROM states s
CROSS JOIN (
    VALUES

    (
        'TPCODL',
        'TP Central Odisha Distribution Limited',
        'Central Odisha electricity distribution company.',
        'https://www.tpcentralodisha.com',
        NULL::VARCHAR
    ),

    (
        'TPNODL',
        'TP Northern Odisha Distribution Limited',
        'Northern Odisha electricity distribution company.',
        'https://www.tpnodl.com',
        NULL::VARCHAR
    ),

    (
        'TPSODL',
        'TP Southern Odisha Distribution Limited',
        'Southern Odisha electricity distribution company.',
        'https://www.tpsouthernodisha.com',
        NULL::VARCHAR
    ),

    (
        'TPWODL',
        'TP Western Odisha Distribution Limited',
        'Western Odisha electricity distribution company.',
        'https://www.tpwesternodisha.com',
        NULL::VARCHAR
    )

) AS d(code, name, description, official_website, consumer_portal_url)

WHERE s.code = 'OD'

ON CONFLICT (code) DO NOTHING;


-- =========================================================
-- 4. SEED STATUS
-- =========================================================

COMMIT;

SELECT
    'PowerBill India master data seeded successfully.'
    AS seed_status;


-- =========================================================
-- 5. VERIFICATION QUERIES
-- =========================================================

SELECT
    region_type,
    COUNT(*) AS total_regions
FROM states
GROUP BY region_type
ORDER BY region_type;


SELECT
    COUNT(*) AS total_consumer_categories
FROM consumer_categories;


SELECT
    s.name AS state_name,
    d.name AS discom_name,
    d.code AS discom_code,
    d.integration_status
FROM discoms d
JOIN states s ON s.id = d.state_id
WHERE s.code = 'OD'
ORDER BY d.name;


-- Confirm no tariffs have been invented by this seed file.
SELECT COUNT(*) AS seeded_tariff_count
FROM tariffs;
