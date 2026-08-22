-- HealScrape PostgreSQL Schema
-- Full production database with scraper registry, audit logs, and healing tracking

CREATE TABLE IF NOT EXISTS sites (
    id VARCHAR PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    url VARCHAR(2048) NOT NULL,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS scraper_registry (
    id VARCHAR PRIMARY KEY,
    domain_name VARCHAR(255) NOT NULL,
    field_key VARCHAR(100) NOT NULL,
    active_selector TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS healing_audit_logs (
    id VARCHAR PRIMARY KEY,
    registry_id VARCHAR REFERENCES scraper_registry(id) ON DELETE SET NULL,
    target_url TEXT NOT NULL,
    broken_selector TEXT NOT NULL,
    healed_selector TEXT NOT NULL,
    confidence_score NUMERIC(4,3) NOT NULL DEFAULT 0.95,
    tokens_saved INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    healed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS snapshots (
    id VARCHAR PRIMARY KEY,
    site_id VARCHAR REFERENCES sites(id) ON DELETE CASCADE,
    url VARCHAR(2048) NOT NULL,
    raw_html TEXT,
    strategy_id VARCHAR REFERENCES strategies(id) ON DELETE SET NULL,
    extracted_data JSONB,
    quality_score NUMERIC(3,2) DEFAULT 0.0,
    fingerprint VARCHAR(32),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS repair_events (
    id VARCHAR PRIMARY KEY,
    site_id VARCHAR REFERENCES sites(id) ON DELETE CASCADE,
    field_name VARCHAR(100),
    failure_type VARCHAR(50) NOT NULL,
    drift_score NUMERIC(4,3),
    status VARCHAR(20) NOT NULL,
    explanation TEXT,
    dom_region TEXT,
    quality_before NUMERIC(3,2),
    quality_after NUMERIC(3,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    repaired_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS scraper_target_configs (
    id SERIAL PRIMARY KEY,
    domain_identifier VARCHAR(255) NOT NULL,
    data_field_key VARCHAR(100) NOT NULL,
    current_active_selector TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT unique_domain_field UNIQUE (domain_identifier, data_field_key)
);

CREATE TABLE IF NOT EXISTS continuous_healing_logs (
    id SERIAL PRIMARY KEY,
    config_id INT REFERENCES scraper_target_configs(id) ON DELETE CASCADE,
    target_url TEXT NOT NULL,
    broken_selector TEXT NOT NULL,
    healed_selector TEXT NOT NULL,
    confidence_rating NUMERIC(4,3) NOT NULL,
    bytes_saved_via_pruning INT NOT NULL,
    latency_duration_ms INT NOT NULL,
    repaired_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Seed data
INSERT INTO scraper_registry (id, domain_name, field_key, active_selector) VALUES
    ('reg-001', 'books.toscrape.com', 'product_price', '.price_color'),
    ('reg-002', 'quotes.toscrape.com', 'quote_text', '.text'),
    ('reg-003', 'mockshop.com', 'retail_price', '.old-price-selector')
ON CONFLICT DO NOTHING;

INSERT INTO scraper_target_configs (domain_identifier, data_field_key, current_active_selector) VALUES
    ('localhost', 'retail_price', '.old-price-selector')
ON CONFLICT DO NOTHING;

INSERT INTO sites (id, name, url) VALUES
    ('site-001', 'books-toscrape-demo', 'https://books.toscrape.com/'),
    ('site-002', 'quotes-toscrape', 'https://quotes.toscrape.com/')
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS intercepted_network_media (
    id SERIAL PRIMARY KEY,
    domain_identifier VARCHAR(255) NOT NULL,
    asset_classification VARCHAR(100) NOT NULL,
    download_link TEXT NOT NULL,
    intercepted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT unique_download_link UNIQUE (download_link)
);
