-- migrate:up
ALTER TABLE relation ADD COLUMN source_title text;

-- migrate:down
ALTER TABLE relation DROP COLUMN source_title;
