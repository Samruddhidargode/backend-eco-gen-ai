-- SQL queries to get test IDs for Postman
-- Run these in your PostgreSQL client (pgAdmin, psql, etc.)

-- 1. Get existing user_id
SELECT id, email, full_name 
FROM users 
LIMIT 5;

-- If no users exist, create a test user:
INSERT INTO users (id, email, full_name, hashed_password, is_active, created_at, updated_at)
VALUES (
    gen_random_uuid(),
    'test@allianz.com',
    'Test User',
    'test_hash_12345',
    true,
    NOW(),
    NOW()
)
RETURNING id, email;

-- 2. Get existing alert_id
SELECT id, severity, message, created_at
FROM alerts
ORDER BY created_at DESC
LIMIT 5;

-- If no alerts exist, they'll be auto-generated when you:
-- a) Create a limit with low threshold
-- b) Create runs that exceed the limit

-- 3. Check project info
SELECT id, name, created_at
FROM projects
LIMIT 1;

-- 4. Check API keys
SELECT id, key_prefix, name, is_active
FROM api_keys
WHERE is_active = true
LIMIT 5;
