-- migrate:up
CREATE TABLE analysis_attempt (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    synthetic boolean NOT NULL,
    cluster_key text NOT NULL,
    evidence jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX analysis_attempt_cohort ON analysis_attempt (synthetic, id DESC);

-- migrate:down
DROP TABLE analysis_attempt;
