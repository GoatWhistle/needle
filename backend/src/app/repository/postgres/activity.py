from datetime import datetime
from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import class_row
from psycopg.types.json import Jsonb

from app.domain.inference import JsonSchema
from app.repository.postgres.refinements import PostgresRefinements
from app.usecase.dto import ModelAnswer, Recommendation, SearchRecord, StoredProposal

LOG_COLUMNS = """
id, session_id, customer_id, engine, query, normalized, intent, shown_family_ids,
available_count, trace, synthetic, created_at, clicked_family_id, ordered
"""
APPEND = "INSERT INTO search_log (" + LOG_COLUMNS + ") VALUES (" + ", ".join(["%s"] * 14) + ")"
GET_RECORD = "SELECT " + LOG_COLUMNS + " FROM search_log WHERE id = %s"
SINCE = "SELECT " + LOG_COLUMNS + " FROM search_log WHERE created_at >= %s ORDER BY created_at, id"
INTERACT = """
UPDATE search_log SET clicked_family_id = %s, ordered = ordered OR %s
WHERE id = %s AND %s = ANY(shown_family_ids)
"""
CREATE_PROPOSAL = """
INSERT INTO proposal (kind, cause, queries, search_count, evidence, synonym_text, family_id,
                      vendor_id, category_id, gap_description, synthetic, analysis_key)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
ON CONFLICT (synthetic, analysis_key) WHERE analysis_key IS NOT NULL DO NOTHING RETURNING id
"""
PROPOSALS = """
SELECT id, status, kind, cause, queries, search_count, evidence, synonym_text, family_id,
       vendor_id, category_id, gap_description, synthetic
FROM proposal
"""
READ_CACHE = """
SELECT task, input_key, model, output, input_tokens, output_tokens
FROM llm_cache WHERE task = %s AND input_key = %s AND model = %s
"""
SAVE_CACHE = """
INSERT INTO llm_cache (task, input_key, model, output, input_tokens, output_tokens)
VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (task, input_key, model) DO NOTHING
"""


class PostgresJournal(PostgresRefinements):
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def append(self, record: SearchRecord) -> None:
        await self.conn.execute(
            APPEND,
            (
                record.id,
                record.session_id,
                record.customer_id,
                record.engine,
                record.query,
                record.normalized,
                Jsonb(record.intent),
                record.shown_family_ids,
                record.available_count,
                Jsonb(record.trace),
                record.synthetic,
                record.created_at,
                record.clicked_family_id,
                record.ordered,
            ),
        )

    async def get(self, id_: UUID) -> SearchRecord | None:
        async with self.conn.cursor(row_factory=class_row(SearchRecord)) as cur:
            await cur.execute(GET_RECORD, (id_,))
            return await cur.fetchone()

    async def since(self, start: datetime) -> list[SearchRecord]:
        async with self.conn.cursor(row_factory=class_row(SearchRecord)) as cur:
            await cur.execute(SINCE, (start,))
            return await cur.fetchall()

    async def interact(self, id_: UUID, family_id: int, ordered: bool) -> bool:
        cur = await self.conn.execute(INTERACT, (family_id, ordered, id_, family_id))
        return cur.rowcount == 1


class PostgresProposals:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def create(self, proposal: Recommendation) -> int:
        id_ = await self._insert(proposal, None)
        if id_ is None:
            raise RuntimeError("Missing proposal identifier")
        return id_

    async def add_analysis(self, proposal: Recommendation, key: str) -> bool:
        return await self._insert(proposal, key) is not None

    async def record_attempt(self, synthetic: bool, key: str, evidence: JsonSchema) -> None:
        await self.conn.execute(
            "INSERT INTO analysis_attempt(synthetic,cluster_key,evidence) VALUES(%s,%s,%s)",
            (synthetic, key, Jsonb(evidence)),
        )

    async def attempts(self, synthetic: bool) -> list[JsonSchema]:
        cur = await self.conn.execute(
            "SELECT evidence FROM analysis_attempt WHERE synthetic=%s ORDER BY id DESC",
            (synthetic,),
        )
        return [row[0] for row in await cur.fetchall() if isinstance(row[0], dict)]

    async def analyzed(self, synthetic: bool, key: str) -> bool:
        cur = await self.conn.execute(
            "SELECT 1 FROM proposal WHERE synthetic=%s AND analysis_key=%s", (synthetic, key)
        )
        return await cur.fetchone() is not None

    async def _insert(self, p: Recommendation, key: str | None) -> int | None:
        cur = await self.conn.execute(
            CREATE_PROPOSAL,
            (
                p.kind,
                p.cause,
                p.queries,
                p.search_count,
                Jsonb(p.evidence),
                p.synonym_text,
                p.family_id,
                p.vendor_id,
                p.category_id,
                p.gap_description,
                p.synthetic,
                key,
            ),
        )
        row = await cur.fetchone()
        return row[0] if row and isinstance(row[0], int) else None

    async def get(self, id_: int) -> StoredProposal | None:
        async with self.conn.cursor(row_factory=class_row(StoredProposal)) as cur:
            await cur.execute(PROPOSALS + " WHERE id=%s", (id_,))
            return await cur.fetchone()

    async def save_evidence(self, id_: int, evidence: JsonSchema) -> None:
        await self.conn.execute(
            "UPDATE proposal SET evidence=%s WHERE id=%s", (Jsonb(evidence), id_)
        )

    async def pending(self, synthetic: bool | None = None) -> list[StoredProposal]:
        async with self.conn.cursor(row_factory=class_row(StoredProposal)) as cur:
            await cur.execute(
                PROPOSALS
                + " WHERE status='pending' AND (%s::boolean IS NULL OR synthetic=%s) ORDER BY id",
                (synthetic, synthetic),
            )
            return await cur.fetchall()

    async def decide(self, id_: int, accept: bool) -> bool:
        cur = await self.conn.execute(
            "UPDATE proposal SET status = %s, decided_at = now() WHERE id = %s AND status = 'pending'",
            ("accepted" if accept else "rejected", id_),
        )
        return cur.rowcount == 1


class PostgresModelCache:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def get(self, task: str, key: str, model: str) -> ModelAnswer | None:
        async with self.conn.cursor(row_factory=class_row(ModelAnswer)) as cur:
            await cur.execute(READ_CACHE, (task, key, model))
            return await cur.fetchone()

    async def save(self, answer: ModelAnswer) -> None:
        await self.conn.execute(
            SAVE_CACHE,
            (
                answer.task,
                answer.input_key,
                answer.model,
                Jsonb(answer.output),
                answer.input_tokens,
                answer.output_tokens,
            ),
        )
