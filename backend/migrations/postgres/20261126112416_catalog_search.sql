-- migrate:up
CREATE TABLE vendor (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    slug text NOT NULL UNIQUE
);

CREATE TABLE category (
    id integer PRIMARY KEY,
    name text NOT NULL,
    parent_id integer REFERENCES category DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE family (
    id integer PRIMARY KEY,
    feed_group_id integer UNIQUE,
    name text NOT NULL,
    vendor_id integer NOT NULL REFERENCES vendor,
    category_id integer NOT NULL REFERENCES category,
    product_type text NOT NULL CHECK (product_type IN ('software', 'hardware', 'service')),
    purpose text,
    attributes jsonb,
    enriched_by text,
    popularity real NOT NULL CHECK (popularity BETWEEN 0 AND 1),
    margin real NOT NULL CHECK (margin BETWEEN 0 AND 1),
    signals_synthetic boolean NOT NULL DEFAULT true
);
CREATE INDEX family_category ON family (category_id);

CREATE TABLE position (
    id integer PRIMARY KEY,
    family_id integer NOT NULL REFERENCES family,
    name text NOT NULL,
    url text NOT NULL,
    description text NOT NULL,
    price bigint NOT NULL CHECK (price >= 0),
    old_price bigint NOT NULL CHECK (old_price >= 0),
    available boolean NOT NULL,
    picture_url text,
    attributes jsonb NOT NULL
);
CREATE INDEX position_family ON position (family_id);
CREATE INDEX position_available ON position (family_id) WHERE available AND price > 0;

CREATE TABLE embedding (
    family_id integer REFERENCES family,
    category_id integer REFERENCES category,
    model text NOT NULL,
    vector real[] NOT NULL CHECK (cardinality(vector) > 0),
    CHECK (num_nonnulls(family_id, category_id) = 1),
    UNIQUE NULLS NOT DISTINCT (family_id, category_id, model)
);

CREATE TABLE synonym (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    text text NOT NULL,
    normalized text NOT NULL UNIQUE,
    vendor_id integer REFERENCES vendor,
    family_id integer REFERENCES family,
    category_id integer REFERENCES category,
    origin text NOT NULL CHECK (origin IN ('catalog', 'enrichment', 'transliteration', 'agent')),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(vendor_id, family_id, category_id) = 1)
);

CREATE TABLE upsell_rule (
    category_id integer REFERENCES category,
    needed_category_id integer REFERENCES category,
    reason text NOT NULL,
    origin text NOT NULL CHECK (origin IN ('briefing', 'team', 'model')),
    CHECK (category_id <> needed_category_id),
    PRIMARY KEY (category_id, needed_category_id)
);

CREATE TABLE relation (
    from_family_id integer REFERENCES family,
    to_family_id integer REFERENCES family,
    kind text NOT NULL CHECK (kind IN ('compatible', 'complements', 'richer_edition', 'analog')),
    source_url text NOT NULL,
    source_quote text,
    CHECK (from_family_id <> to_family_id),
    PRIMARY KEY (from_family_id, to_family_id, kind)
);

CREATE TABLE customer (
    id integer PRIMARY KEY,
    name text NOT NULL,
    segment text NOT NULL CHECK (segment IN ('smb', 'corporate', 'government', 'individual')),
    purchased_family_ids integer[] NOT NULL,
    synthetic boolean NOT NULL
);

CREATE TABLE search_log (
    id uuid PRIMARY KEY,
    session_id uuid NOT NULL,
    customer_id integer REFERENCES customer,
    engine text NOT NULL CHECK (engine IN ('smart', 'baseline')),
    query text NOT NULL,
    normalized text NOT NULL,
    intent jsonb NOT NULL,
    shown_family_ids integer[] NOT NULL,
    available_count integer NOT NULL CHECK (available_count >= 0),
    trace jsonb NOT NULL,
    clicked_family_id integer REFERENCES family,
    ordered boolean NOT NULL DEFAULT false,
    synthetic boolean NOT NULL,
    created_at timestamptz NOT NULL
);
CREATE INDEX search_log_metrics ON search_log (engine, synthetic, created_at);
CREATE INDEX search_log_session ON search_log (session_id, created_at);

CREATE TABLE proposal (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind text NOT NULL CHECK (kind IN ('synonym', 'catalog_gap')),
    cause text NOT NULL CHECK (cause IN ('not_in_catalog', 'not_found', 'unavailable', 'ambiguous')),
    queries text[] NOT NULL CHECK (cardinality(queries) > 0),
    search_count integer NOT NULL CHECK (search_count > 0),
    synonym_text text,
    vendor_id integer REFERENCES vendor,
    family_id integer REFERENCES family,
    category_id integer REFERENCES category,
    gap_description text,
    evidence jsonb NOT NULL,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','accepted','rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    decided_at timestamptz,
    CHECK (
        (kind = 'synonym' AND synonym_text IS NOT NULL AND
         num_nonnulls(vendor_id, family_id, category_id) = 1) OR
        (kind = 'catalog_gap' AND gap_description IS NOT NULL)
    )
);

CREATE TABLE llm_cache (
    task text NOT NULL CHECK (task IN ('intent', 'judge')),
    input_key text NOT NULL,
    output jsonb NOT NULL,
    model text NOT NULL,
    input_tokens integer,
    output_tokens integer,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (task, input_key, model)
);

CREATE TABLE seed_revision (
    component text PRIMARY KEY,
    digest text NOT NULL
);

-- migrate:down
DROP TABLE seed_revision, llm_cache, proposal, search_log, customer, relation, upsell_rule,
    synonym, embedding, position, family, category, vendor;
