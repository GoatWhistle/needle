-- migrate:up
CREATE TABLE search_refinement (
    search_id uuid PRIMARY KEY REFERENCES search_log(id) ON DELETE CASCADE,
    session_id uuid NOT NULL,
    status text NOT NULL CHECK (status IN ('eligible','pending','unavailable','retained','accepted')),
    deadline_at timestamptz NOT NULL,
    initial_result jsonb NOT NULL,
    final_result jsonb,
    initial_ids bigint[] NOT NULL,
    final_ids bigint[] NOT NULL DEFAULT '{}'
);
CREATE TABLE search_interaction_version (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    search_id uuid NOT NULL REFERENCES search_log(id) ON DELETE CASCADE,
    family_id bigint NOT NULL,
    revision integer NOT NULL CHECK (revision IN (1,2)),
    ordered boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX search_log_recent_idx ON search_log (created_at DESC, id DESC) WHERE NOT synthetic;

-- migrate:down
DROP INDEX search_log_recent_idx;
DROP TABLE search_interaction_version;
DROP TABLE search_refinement;
