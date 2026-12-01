CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS listings (
    id           TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    locality     TEXT NOT NULL,
    price_inr    BIGINT NOT NULL CHECK (price_inr > 0),
    bhk          INT NOT NULL,
    area_sqft    INT,
    floor        INT,
    parking      BOOLEAN,
    furnishing   TEXT,
    amenities    TEXT[] NOT NULL DEFAULT '{}',
    possession   TEXT,
    description  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS chunks (
    id            BIGSERIAL PRIMARY KEY,
    source_type   TEXT NOT NULL CHECK (source_type IN ('listing', 'doc')),
    source_id     TEXT NOT NULL,
    heading       TEXT NOT NULL DEFAULT '',
    text          TEXT NOT NULL,
    embedding     vector(384) NOT NULL,
    content_hash  TEXT NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS chunks_embedding_idx
    ON chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS viewings (
    id               BIGSERIAL PRIMARY KEY,
    confirmation_id  TEXT NOT NULL UNIQUE,
    listing_id       TEXT NOT NULL REFERENCES listings(id),
    buyer_name       TEXT NOT NULL,
    buyer_phone      TEXT NOT NULL,
    preferred_at     TIMESTAMPTZ NOT NULL,
    status           TEXT NOT NULL DEFAULT 'requested',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (listing_id, buyer_phone, preferred_at)
);

CREATE TABLE IF NOT EXISTS usage_counters (
    scope  TEXT NOT NULL,
    key    TEXT NOT NULL,
    count  INT  NOT NULL DEFAULT 0,
    PRIMARY KEY (scope, key)
);