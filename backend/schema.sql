-- Database Schema for Liquidation Lot Shoe-Biz Application
-- PostgreSQL (Supabase)

-- ============================================
-- 1. Cities Table (MP cities with market coefficients)
-- ============================================
CREATE TABLE IF NOT EXISTS cities (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    state VARCHAR(50) DEFAULT 'Madhya Pradesh',
    population INTEGER,
    retail_density INTEGER,      -- Number of retail stores
    youth_percentage DECIMAL(5, 2), -- Percentage of population aged 18-35
    sneaker_culture_score DECIMAL(3, 2), -- 0.00 to 1.00
    market_coefficient DECIMAL(3, 2) NOT NULL, -- Sell score weight
    max_price_threshold INTEGER,  -- Maximum price point for this market
    avg_income_level VARCHAR(20), -- low, medium, high
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed city data (Madhya Pradesh)
INSERT INTO cities (name, population, retail_density, youth_percentage, sneaker_culture_score, market_coefficient, max_price_threshold, avg_income_level) VALUES
('Indore', 3270000, 85, 42.5, 0.95, 0.95, 6000, 'high'),
('Bhopal', 2370000, 58, 38.0, 0.80, 0.80, 5000, 'medium'),
('Rau', 65000, 22, 55.0, 0.85, 0.85, 4500, 'medium'),
('Mhow', 75000, 12, 29.0, 0.55, 0.55, 3500, 'low'),
('Dewas', 290000, 15, 33.0, 0.50, 0.50, 3000, 'low')
ON CONFLICT (name) DO NOTHING;

-- ============================================
-- 2. Sneakers Table (catalog from StockX/GOAT scraping)
-- ============================================
CREATE TABLE IF NOT EXISTS sneakers (
    id SERIAL PRIMARY KEY,
    style_code VARCHAR(50) NOT NULL UNIQUE, -- e.g., DD1503-101
    brand VARCHAR(50) NOT NULL,             -- Nike, Adidas, Jordan, etc.
    model VARCHAR(100) NOT NULL,            -- Dunk Low, Jordan 1, Yeezy 350, etc.
    full_name VARCHAR(255),                 -- Nike Dunk Low "Panda" Black/White
    colorway VARCHAR(100),                  -- Black/White, Chicago, Triple White
    release_date DATE,
    retail_price_usd DECIMAL(10, 2),
    retail_price_inr DECIMAL(10, 2),
    category VARCHAR(50),                   -- Lifestyle, Performance, Basketball
    popularity_score INTEGER,               -- 0-100 based on search volume
    image_url TEXT,                         -- Primary product image
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Indexes for fast lookup
    INDEX idx_style_code (style_code),
    INDEX idx_brand (brand),
    INDEX idx_model (model),
    INDEX idx_popularity (popularity_score DESC)
);

-- Sample sneaker data
INSERT INTO sneakers (style_code, brand, model, full_name, colorway, retail_price_inr, category, popularity_score) VALUES
('DD1503-101', 'Nike', 'Dunk Low', 'Nike Dunk Low "Panda"', 'Black/White', 7495, 'Lifestyle', 95),
('555088-105', 'Nike', 'Air Jordan 1', 'Air Jordan 1 Retro High OG "Chicago"', 'Chicago', 16295, 'Lifestyle', 98),
('GY7657', 'Adidas', 'Yeezy Boost 350 V2', 'Yeezy Boost 350 V2 "Onyx"', 'Onyx', 19999, 'Lifestyle', 92),
('B75806', 'Adidas', 'Samba', 'Adidas Samba OG "Black White"', 'Black/White', 8999, 'Lifestyle', 88)
ON CONFLICT (style_code) DO NOTHING;

-- ============================================
-- 3. Price Cache Table (scraped e-commerce prices)
-- ============================================
CREATE TABLE IF NOT EXISTS price_cache (
    id SERIAL PRIMARY KEY,
    sneaker_id INTEGER REFERENCES sneakers(id) ON DELETE CASCADE,
    source VARCHAR(50) NOT NULL,            -- amazon, myntra, flipkart, ajio
    product_title TEXT,
    current_price DECIMAL(10, 2),
    original_price DECIMAL(10, 2),
    discount_percent INTEGER,
    availability BOOLEAN DEFAULT true,
    product_url TEXT,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,                   -- TTL: 24 hours

    -- Composite index for fast lookup
    INDEX idx_sneaker_source (sneaker_id, source),
    INDEX idx_expires_at (expires_at)
);

-- ============================================
-- 4. Trend Cache Table (Google Trends data)
-- ============================================
CREATE TABLE IF NOT EXISTS trend_cache (
    id SERIAL PRIMARY KEY,
    sneaker_id INTEGER REFERENCES sneakers(id) ON DELETE CASCADE,
    search_term VARCHAR(255) NOT NULL,
    region VARCHAR(10) DEFAULT 'IN',        -- India
    timeframe VARCHAR(50) DEFAULT 'today 1-m', -- Last 30 days
    trend_score DECIMAL(5, 2),              -- Normalized 0-100
    interest_over_time JSONB,               -- Time series data
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,                   -- TTL: 12 hours

    INDEX idx_sneaker_id (sneaker_id),
    INDEX idx_expires_at (expires_at)
);

-- ============================================
-- 5. Scan History Table (user scans - optional)
-- ============================================
CREATE TABLE IF NOT EXISTS scan_history (
    id SERIAL PRIMARY KEY,
    sneaker_id INTEGER REFERENCES sneakers(id),
    city_id INTEGER REFERENCES cities(id),
    sell_score DECIMAL(4, 2),               -- 0.00 to 10.00
    min_price DECIMAL(10, 2),               -- Minimum scraped price
    suggested_cost_lower DECIMAL(10, 2),    -- Buy lower bound
    suggested_cost_upper DECIMAL(10, 2),    -- Buy upper bound
    trend_score DECIMAL(5, 2),
    user_decision VARCHAR(20),              -- bought, passed, pending
    actual_cost DECIMAL(10, 2),             -- What user actually paid (if bought)
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_scanned_at (scanned_at DESC),
    INDEX idx_city_id (city_id)
);

-- ============================================
-- 6. Authenticity Checks Table (Phase 2)
-- ============================================
CREATE TABLE IF NOT EXISTS authenticity_checks (
    id SERIAL PRIMARY KEY,
    scan_id INTEGER REFERENCES scan_history(id),
    confidence_score DECIMAL(5, 2),         -- 0-100
    is_authentic BOOLEAN,
    model_used VARCHAR(50),                 -- clip-zero-shot, efficientnet-custom
    multi_photo_validation JSONB,           -- Array of photo results
    flagged_issues TEXT[],                  -- Array of suspicious findings
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- Utility Functions
-- ============================================

-- Function to clean expired cache entries
CREATE OR REPLACE FUNCTION clean_expired_cache() RETURNS void AS $$
BEGIN
    DELETE FROM price_cache WHERE expires_at < NOW();
    DELETE FROM trend_cache WHERE expires_at < NOW();
END;
$$ LANGUAGE plpgsql;

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_modified_column() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-update updated_at
CREATE TRIGGER update_cities_modtime
    BEFORE UPDATE ON cities
    FOR EACH ROW
    EXECUTE FUNCTION update_modified_column();

CREATE TRIGGER update_sneakers_modtime
    BEFORE UPDATE ON sneakers
    FOR EACH ROW
    EXECUTE FUNCTION update_modified_column();

-- ============================================
-- Indexes for Performance
-- ============================================

-- Full-text search on sneaker names (for fuzzy matching)
CREATE INDEX IF NOT EXISTS idx_sneaker_fulltext
ON sneakers USING GIN (to_tsvector('english', full_name || ' ' || brand || ' ' || model));

-- Composite index for common queries
CREATE INDEX IF NOT EXISTS idx_sneaker_brand_model
ON sneakers (brand, model);

-- ============================================
-- Sample Queries (for testing)
-- ============================================

-- Query 1: Get all data for a style code
-- SELECT * FROM sneakers WHERE style_code = 'DD1503-101';

-- Query 2: Get cached prices for a sneaker
-- SELECT pc.* FROM price_cache pc
-- JOIN sneakers s ON pc.sneaker_id = s.id
-- WHERE s.style_code = 'DD1503-101'
-- AND pc.expires_at > NOW();

-- Query 3: Get city market data
-- SELECT * FROM cities ORDER BY market_coefficient DESC;

-- Query 4: Find sneakers by brand
-- SELECT * FROM sneakers WHERE brand = 'Nike' ORDER BY popularity_score DESC LIMIT 10;

-- Query 5: Get scan history for a city
-- SELECT sh.*, s.full_name, c.name as city_name
-- FROM scan_history sh
-- JOIN sneakers s ON sh.sneaker_id = s.id
-- JOIN cities c ON sh.city_id = c.id
-- WHERE c.name = 'Indore'
-- ORDER BY sh.scanned_at DESC
-- LIMIT 20;

-- ============================================
-- Notes
-- ============================================
-- 1. Run this schema on Supabase free tier (500MB, 50K rows)
-- 2. TTL cleanup can be done via cron job or manual: SELECT clean_expired_cache();
-- 3. For production, add proper indexes based on query patterns
-- 4. Consider partitioning scan_history by date for large datasets
