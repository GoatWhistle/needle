-- migrate:up
ALTER TABLE llm_cache DROP CONSTRAINT llm_cache_task_check;
ALTER TABLE llm_cache ADD CONSTRAINT llm_cache_task_check
    CHECK (task IN ('intent', 'judge', 'enrichment', 'analyst', 'query_rewrite'));

-- migrate:down
ALTER TABLE llm_cache DROP CONSTRAINT llm_cache_task_check;
DELETE FROM llm_cache WHERE task = 'query_rewrite';
ALTER TABLE llm_cache ADD CONSTRAINT llm_cache_task_check
    CHECK (task IN ('intent', 'judge', 'enrichment', 'analyst'));
