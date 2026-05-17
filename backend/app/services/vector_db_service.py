"""Vector DB service — BYO Pinecone/Weaviate for DIY tier."""
from typing import Optional
from app.core.security import decrypt_value
from app.core.config import get_settings
from app.models.database import VectorDbConfig
from sqlalchemy import select
from app.core.database import AsyncSessionLocal

settings = get_settings()


class BaseVectorDbService:
    """Abstract base for BYO vector DB providers."""

    def is_configured(self) -> bool:
        raise NotImplementedError

    async def search(self, query_embedding: list[float], top_k: int = 4) -> list[dict]:
        raise NotImplementedError

    async def upsert(self, chunks: list[dict]):
        raise NotImplementedError

    async def test_connection(self) -> tuple[bool, str, Optional[int]]:
        raise NotImplementedError


class PineconeService(BaseVectorDbService):
    def __init__(self, api_key: str, index_name: str, environment: str = "us-east-1"):
        self.api_key = api_key
        self.index_name = index_name
        self.environment = environment
        self._client = None

    def is_configured(self) -> bool:
        return bool(self.api_key and self.index_name)

    def _get_client(self):
        if self._client is None:
            from pinecone import Pinecone
            self._client = Pinecone(api_key=self.api_key)
        return self._client

    async def search(self, query_embedding: list[float], top_k: int = 4) -> list[dict]:
        try:
            index = self._get_client().Index(self.index_name)
            result = index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                namespace="cfe",  # namespace per customer to isolate
            )
            return [
                {"text": r["metadata"].get("text", ""), "score": float(r["score"])}
                for r in result.get("matches", [])
            ]
        except Exception as e:
            return []

    async def upsert(self, chunks: list[dict]):
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(settings.openai_embedding_model)
        index = self._get_client().Index(self.index_name)
        vectors = []
        for chunk in chunks:
            embedding = model.encode([chunk["text"]]).tolist()[0]
            vectors.append({
                "id": chunk["chunk_id"],
                "values": embedding,
                "metadata": {"text": chunk["text"]},
            })
        index.upsert(vectors, namespace="cfe")

    async def test_connection(self) -> tuple[bool, str, Optional[int]]:
        try:
            pc = self._get_client()
            index = pc.Index(self.index_name)
            stats = index.describe_index_stats()
            dim = stats.get("dimension")
            return True, "Connected successfully", dim
        except Exception as exc:
            return False, str(exc), None


class WeaviateService(BaseVectorDbService):
    def __init__(self, url: str, api_key: str):
        self.url = url.rstrip("/")
        self.api_key = api_key
        self._client = None

    def is_configured(self) -> bool:
        return bool(self.url)

    def _get_client(self):
        if self._client is None:
            import weaviate
            self._client = weaviate.Client(
                url=self.url,
                auth_client_secret=weaviate.AuthApiKey(self.api_key) if self.api_key else None,
            )
        return self._client

    async def search(self, query_embedding: list[float], top_k: int = 4) -> list[dict]:
        try:
            client = self._get_client()
            result = client.query.get(
                "CFE_Chunk", ["text", "_distance"]
            ).with_near_vector({"vector": query_embedding}).with_limit(top_k).do()
            hits = result.get("data", {}).get("Get", {}).get("CFE_Chunk", [])
            return [{"text": h.get("text", ""), "score": 1 - h.get("_distance", 0)} for h in hits]
        except Exception:
            return []

    async def upsert(self, chunks: list[dict]):
        client = self._get_client()
        with client.batch as batch:
            for chunk in chunks:
                batch.add_object(
                    class_name="CFE_Chunk",
                    properties={"text": chunk["text"]},
                    vector=chunk["embedding"]
                )

    async def test_connection(self) -> tuple[bool, str, Optional[int]]:
        try:
            client = self._get_client()
            meta = client.get_meta()
            return True, f"Connected to Weaviate {meta.get('version', 'unknown')}", None
        except Exception as exc:
            return False, str(exc), None


# ── Factory ────────────────────────────────────────────────────────────

_vector_db_services: dict[str, BaseVectorDbService] = {}


async def get_vector_db_service(user_id: str) -> Optional[BaseVectorDbService]:
    """Load and cache vector DB service for a user."""
    if user_id in _vector_db_services:
        return _vector_db_services[user_id]

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(VectorDbConfig).where(VectorDbConfig.user_id == user_id)
        )
        config = result.scalar_one_or_none()
        if not config:
            return None

        api_key = decrypt_value(config.encrypted_api_key.encode())
        if config.provider == "pinecone":
            svc = PineconeService(api_key, config.index_name, config.environment or "us-east-1")
        elif config.provider == "weaviate":
            svc = WeaviateService(f"https://{config.index_name}", api_key)
        else:
            return None

        _vector_db_services[user_id] = svc
        return svc


async def save_vector_db_config(
    user_id: str, provider: str, api_key: str, index_name: str, environment: str = None
) -> VectorDbConfig:
    """Save or update a user's BYO vector DB configuration."""
    from app.core.security import encrypt_value

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(VectorDbConfig).where(VectorDbConfig.user_id == user_id)
        )
        existing = result.scalar_one_or_none()

        encrypted_key = encrypt_value(api_key)
        if existing:
            existing.provider = provider
            existing.encrypted_api_key = encrypted_key.decode() if isinstance(encrypted_key, bytes) else encrypted_key
            existing.index_name = index_name
            existing.environment = environment
            config = existing
        else:
            from app.models.database import VectorDbConfig as DBVectorDbConfig
            config = DBVectorDbConfig(
                user_id=user_id,
                provider=provider,
                encrypted_api_key=encrypted_key.decode() if isinstance(encrypted_key, bytes) else encrypted_key,
                index_name=index_name,
                environment=environment,
            )
            db.add(config)

        await db.commit()
        return config


async def delete_vector_db_config(user_id: str):
    """Delete BYO vector DB config for a user."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(VectorDbConfig).where(VectorDbConfig.user_id == user_id)
        )
        config = result.scalar_one_or_none()
        if config:
            await db.delete(config)
            await db.commit()
    _vector_db_services.pop(user_id, None)