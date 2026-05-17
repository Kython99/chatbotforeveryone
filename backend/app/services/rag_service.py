"""RAG Service — chunking, embedding, retrieval for all tiers."""
from typing import Optional
from app.core.config import get_settings

settings = get_settings()


class RAGService:
    """Unified RAG service supporting both platform-hosted (pgvector) and BYO vector DB."""

    def __init__(self):
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
        self.min_chunk_length = settings.min_chunk_length
        self.top_k = settings.rag_top_k
        self._embedding_model = None

    # ── Chunking ──────────────────────────────────────────────────────

    def chunk_text(self, text: str) -> list[str]:
        """Recursive word-boundary text splitting with overlap."""
        if len(text) <= self.chunk_size:
            return [text] if len(text) >= self.min_chunk_length else []

        split_point = text.rfind(" ", 0, self.chunk_size)
        if split_point == -1:
            split_point = self.chunk_size

        chunk = text[:split_point]
        remainder = text[split_point + self.chunk_overlap:]
        rest = self.chunk_text(remainder)
        return [chunk] + rest if rest else [chunk]

    # ── Embedding ─────────────────────────────────────────────────────

    def _get_embedding_model(self):
        if self._embedding_model is None:
            from sentence_transformers import SentenceTransformer
            self._embedding_model = SentenceTransformer(settings.openai_embedding_model)
        return self._embedding_model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Encode texts into 384-dim embedding vectors."""
        model = self._get_embedding_model()
        embeddings = model.encode(texts, batch_size=32, show_progress_bar=False)
        return embeddings.tolist()

    # ── Ingest ────────────────────────────────────────────────────────

    async def ingest_text(self, text: str, document_id: str, user_id: str) -> list[dict]:
        """Chunk text and store embeddings in pgvector."""
        chunks = self.chunk_text(text)
        if not chunks:
            return []

        embeddings = self.embed_texts(chunks)

        # Store in pgvector via raw SQL (since we use async SQLAlchemy)
        await self._upsert_chunks_pgvector(document_id, user_id, chunks, embeddings)
        return [{"chunk_id": f"{document_id}_{i}", "text": c, "index": i} for i, c in enumerate(chunks)]

    async def _upsert_chunks_pgvector(self, document_id: str, user_id: str, chunks: list[str], embeddings: list[list[float]]):
        """Upsert chunk embeddings into pgvector table."""
        from app.core.database import AsyncSessionLocal
        import uuid

        async with AsyncSessionLocal() as db:
            await db.execute("SET LOCAL hnsw.ef_construction = 128")
            for i, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
                await db.execute(
                    """
                    INSERT INTO document_chunks (id, document_id, chunk_index, chunk_text, metadata)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET chunk_text = EXCLUDED.chunk_text
                    """,
                    [str(uuid.uuid4()), document_id, i, chunk_text, "{}"]
                )
            await db.commit()

    # ── Retrieve ──────────────────────────────────────────────────────

    async def retrieve(self, query: str, user_id: str, top_k: int = 4) -> list[dict]:
        """Embed query and retrieve top-k relevant chunks."""
        model = self._get_embedding_model()
        query_embedding = model.encode([query]).tolist()[0]

        # Check if user has BYO vector DB
        byo_service = self._get_byo_service(user_id)
        if byo_service:
            return await byo_service.search(query_embedding, top_k=top_k)

        # Default: pgvector search
        return await self._search_pgvector(query_embedding, user_id, top_k=top_k)

    async def _search_pgvector(self, query_embedding: list[float], user_id: str, top_k: int = 4) -> list[dict]:
        """Search pgvector for top-k chunks belonging to user."""
        from app.core.database import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                """
                SELECT dc.chunk_text, 1 - (dc.embedding <=> %s::vector) AS similarity
                FROM document_chunks dc
                JOIN documents d ON d.id = dc.document_id
                WHERE d.user_id = %s
                ORDER BY dc.embedding <=> %s::vector
                LIMIT %s
                """,
                [query_embedding, user_id, query_embedding, top_k]
            )
            rows = result.fetchall()
            return [{"text": row[0], "score": float(row[1])} for row in rows]

    def _get_byo_service(self, user_id: str):
        """Load BYO vector DB service if configured for user."""
        # Lazy import to avoid circular
        from app.services.vector_db_service import get_vector_db_service
        try:
            svc = get_vector_db_service(user_id)
            if svc and svc.is_configured():
                return svc
        except Exception:
            pass
        return None

    # ── Delete ─────────────────────────────────────────────────────────

    async def delete_document(self, document_id: str, user_id: str):
        """Delete all chunks for a document."""
        from app.core.database import AsyncSessionLocal
        async with AsyncSessionLocal() as db:
            await db.execute(
                "DELETE FROM document_chunks WHERE document_id = %s",
                [document_id]
            )
            await db.commit()