-- migrate:up
ALTER TABLE proposal ADD COLUMN synthetic boolean NOT NULL DEFAULT false;
ALTER TABLE proposal ADD COLUMN analysis_key text;
CREATE UNIQUE INDEX proposal_analysis_key ON proposal(synthetic, analysis_key)
WHERE analysis_key IS NOT NULL;

-- migrate:down
DROP INDEX proposal_analysis_key;
ALTER TABLE proposal DROP COLUMN analysis_key, DROP COLUMN synthetic;
