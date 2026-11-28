-- migrate:up
CREATE TABLE assortment_decision (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    group_key text NOT NULL,
    synthetic boolean NOT NULL,
    outcome text NOT NULL,
    basis text NOT NULL,
    family_id bigint REFERENCES family(id),
    decided_at timestamptz NOT NULL,
    queries text[] NOT NULL,
    first_search_at timestamptz NOT NULL,
    last_search_at timestamptz NOT NULL,
    sessions integer NOT NULL,
    searches integer NOT NULL,
    CONSTRAINT assortment_decision_outcome CHECK (
        outcome IN ('present', 'absent_in_feed', 'insufficient_data')
        AND (outcome = 'present') = (family_id IS NOT NULL)
    ),
    CONSTRAINT assortment_decision_basis CHECK (length(btrim(basis)) BETWEEN 1 AND 500),
    CONSTRAINT assortment_decision_demand CHECK (
        cardinality(queries) > 0 AND sessions BETWEEN 1 AND searches
        AND first_search_at <= last_search_at
    )
);
CREATE INDEX assortment_decision_latest ON assortment_decision(synthetic, group_key, id DESC);

-- migrate:down
DROP TABLE assortment_decision;
