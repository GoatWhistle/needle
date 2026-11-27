-- migrate:up
ALTER TABLE position ADD UNIQUE (family_id, id);
ALTER TABLE family ADD COLUMN enrichment_source integer,
    ADD FOREIGN KEY (id, enrichment_source) REFERENCES position (family_id, id);
ALTER TABLE family ADD COLUMN enrichment_synonyms text[] NOT NULL DEFAULT '{}';
ALTER TABLE family ADD COLUMN offer_compatibility jsonb NOT NULL DEFAULT '{}';

-- migrate:down
ALTER TABLE family DROP COLUMN enrichment_source, DROP COLUMN enrichment_synonyms,
                   DROP COLUMN offer_compatibility;
ALTER TABLE position DROP CONSTRAINT position_family_id_id_key;
