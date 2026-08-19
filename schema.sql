-- ============================================================
-- BARREL LEDGER - SQL SCHEMA
-- This is what the Django models.py files above generate when you run:
--   python manage.py makemigrations
--   python manage.py migrate
-- Shown here explicitly (Postgres syntax) so you can see the real DB shape
-- without needing to read Django ORM code.
-- ============================================================

-- ---------- USERS (Django's built-in auth_user, simplified) ----------
CREATE TABLE auth_user (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(150) UNIQUE NOT NULL,
    email         VARCHAR(254) NOT NULL,
    password      VARCHAR(128) NOT NULL,   -- Django hashes this, never store plaintext
    date_joined   TIMESTAMP NOT NULL DEFAULT now()
);

-- ---------- WHISKEY MASTER CATALOG ----------
CREATE TABLE distillery (
    id        SERIAL PRIMARY KEY,
    name      VARCHAR(120) UNIQUE NOT NULL,
    location  VARCHAR(120),
    notes     TEXT
);

CREATE TABLE brand (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(120) UNIQUE NOT NULL,
    website  VARCHAR(200)
);

CREATE TABLE whiskey_product (
    id                   SERIAL PRIMARY KEY,
    brand_id             INTEGER NOT NULL REFERENCES brand(id) ON DELETE RESTRICT,
    name                 VARCHAR(200) NOT NULL,
    slug                 VARCHAR(220) UNIQUE NOT NULL,
    spirit_type          VARCHAR(20) NOT NULL DEFAULT 'bourbon',
    distillery_id        INTEGER REFERENCES distillery(id) ON DELETE SET NULL,
    mash_bill_note       VARCHAR(200),
    abv                  NUMERIC(4,1),
    proof                NUMERIC(5,1),
    age_statement_years  SMALLINT,
    msrp                 NUMERIC(8,2),
    batch_or_barrel_code VARCHAR(50),
    is_limited_release   BOOLEAN NOT NULL DEFAULT FALSE,
    release_year         SMALLINT,
    description          TEXT,
    created_at           TIMESTAMP NOT NULL DEFAULT now(),
    updated_at           TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE (brand_id, name, batch_or_barrel_code)
);
CREATE INDEX idx_whiskey_product_batch_code ON whiskey_product(batch_or_barrel_code);

CREATE TABLE whiskey_image (
    id          SERIAL PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES whiskey_product(id) ON DELETE CASCADE,
    image       VARCHAR(255) NOT NULL,   -- file path, e.g. whiskeys/blantons/abc123.jpg
    is_primary  BOOLEAN NOT NULL DEFAULT FALSE,
    caption     VARCHAR(200),
    uploaded_at TIMESTAMP NOT NULL DEFAULT now()
);

-- Your NBC barrel-code key, as data instead of hardcoded text
CREATE TABLE sourcing_rule (
    id                  SERIAL PRIMARY KEY,
    label               VARCHAR(50) NOT NULL,          -- "16xx", "C1-C6"
    min_code            INTEGER NOT NULL,
    max_code            INTEGER NOT NULL,
    source_distillery_id INTEGER REFERENCES distillery(id) ON DELETE SET NULL,
    source_text         VARCHAR(200) NOT NULL,
    mash_bill_note      VARCHAR(200),
    confidence          VARCHAR(10) NOT NULL DEFAULT 'rumored', -- confirmed/rumored/nda
    notes               TEXT
);
CREATE INDEX idx_sourcing_rule_range ON sourcing_rule(min_code, max_code);

-- ---------- USER COLLECTIONS ----------
CREATE TABLE user_bottle (
    id                      SERIAL PRIMARY KEY,
    user_id                 INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    product_id              INTEGER NOT NULL REFERENCES whiskey_product(id) ON DELETE RESTRICT,
    status                  VARCHAR(10) NOT NULL DEFAULT 'sealed', -- sealed/open/finished/wishlist
    fill_percent            SMALLINT NOT NULL DEFAULT 100,
    purchase_date           DATE,
    purchase_price          NUMERIC(8,2),
    purchase_location       VARCHAR(200),
    barrel_number           VARCHAR(50),
    is_private_pick         BOOLEAN NOT NULL DEFAULT FALSE,
    pick_details            TEXT,
    current_estimated_value NUMERIC(8,2),
    photo                   VARCHAR(255),
    added_at                TIMESTAMP NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX idx_user_bottle_user_status ON user_bottle(user_id, status);

-- ---------- REVIEWS ----------
CREATE TABLE review (
    id                 SERIAL PRIMARY KEY,
    user_id            INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    product_id         INTEGER NOT NULL REFERENCES whiskey_product(id) ON DELETE CASCADE,
    bottle_id          INTEGER REFERENCES user_bottle(id) ON DELETE SET NULL,
    review_date        DATE NOT NULL,
    overall_rating     NUMERIC(3,1) NOT NULL,   -- 0.0 - 5.0
    nose_rating        SMALLINT,                 -- 1-10, radar chart axis
    palate_rating      SMALLINT,
    finish_rating      SMALLINT,
    value_rating       SMALLINT,
    proof_heat_rating  SMALLINT,
    tasting_notes      TEXT NOT NULL,
    pour_date          DATE,
    created_at         TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE (user_id, bottle_id)
);

-- ---------- PRICING / SCRAPING ----------
CREATE TABLE retail_source (
    id        SERIAL PRIMARY KEY,
    name      VARCHAR(100) UNIQUE NOT NULL,   -- "Hi Proof", "Remedy Liquors"
    base_url  VARCHAR(200) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE price_listing (
    id               SERIAL PRIMARY KEY,
    product_id       INTEGER NOT NULL REFERENCES whiskey_product(id) ON DELETE CASCADE,
    retail_source_id INTEGER NOT NULL REFERENCES retail_source(id) ON DELETE CASCADE,
    price            NUMERIC(8,2) NOT NULL,
    in_stock         BOOLEAN NOT NULL DEFAULT TRUE,
    product_url      VARCHAR(500) NOT NULL,
    source_type      VARCHAR(10) NOT NULL DEFAULT 'scraper',  -- scraper / manual
    scraped_at       TIMESTAMP NOT NULL DEFAULT now(),
    is_new_low       BOOLEAN NOT NULL DEFAULT FALSE,
    is_good_deal     BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX idx_price_listing_product_source_time
    ON price_listing(product_id, retail_source_id, scraped_at);
