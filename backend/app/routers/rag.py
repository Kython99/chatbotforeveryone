"""RAG router — document upload, ingest, search, management."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from app.dependencies import get_db, get_current_user
from app.models.database import User, Document, DocumentStatus, Tier
from app.schemas.schemas import (
    TextIngestRequest, DocumentResponse, DocumentListResponse,
    RagSearchResponse, SourceCitation
)
from app.services.rag_service import RAGService

router = APIRouter()
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


# ── Document Upload (Managed/Enterprise) ──────────────────────────────

@router.post("/documents", response_model=DocumentResponse, status_code=201)
async def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    widget_token_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.tier == Tier.DIY:
        raise HTTPException(status_code=403, detail="Document upload is not available on the DIY plan. Connect your own Pinecone or Weaviate account in Settings.")

    if file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB.")

    allowed_types = ["application/pdf", "text/plain", "text/markdown", "text/markdown"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}. Please upload PDF, TXT, or MD files.")

    # Save file to S3 (or local storage for dev)
    import os
    storage_dir = "/tmp/cfe-documents"
    os.makedirs(storage_dir, exist_ok=True)
    import uuid as uuid_mod
    doc_id = uuid_mod.uuid4()
    ext = file.filename.split(".")[-1] if "." in file.filename else "bin"
    storage_path = f"{doc_id}.{ext}"

    content = await file.read()
    full_path = os.path.join(storage_dir, storage_path)
    with open(full_path, "wb") as f:
        f.write(content)

    doc = Document(
        id=doc_id,
        user_id=user.id,
        widget_token_id=widget_token_id,
        filename=file.filename,
        file_type=ext,
        file_size_bytes=len(content),
        status=DocumentStatus.PENDING,
        storage_path=storage_path,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # Queue background processing
    background.add_task(process_document_task, str(doc_id), storage_dir)

    return _doc_response(doc)


@router.post("/ingest/text", response_model=DocumentResponse, status_code=201)
async def ingest_text(
    req: TextIngestRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.tier == Tier.DIY:
        raise HTTPException(status_code=403, detail="Text ingest is not available on DIY plan.")

    doc = Document(
        user_id=user.id,
        filename=req.filename,
        file_type="txt",
        status=DocumentStatus.PENDING,
    )
    db.add(doc)
    await db.flush()

    # Process inline (small text — synchronous for UX)
    rag = RAGService()
    try:
        chunks = await rag.ingest_text(req.content, document_id=str(doc.id), user_id=str(user.id))
        doc.chunk_count = len(chunks)
        doc.status = DocumentStatus.DONE
        doc.processed_at = datetime.utcnow()
    except Exception as exc:
        doc.status = DocumentStatus.FAILED
        doc.error_message = str(exc)

    await db.commit()
    await db.refresh(doc)
    return _doc_response(doc)


# ── Document List / Get / Delete ──────────────────────────────────────

@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(Document.user_id == user.id).order_by(Document.created_at.desc())
    )
    docs = result.scalars().all()
    return DocumentListResponse(documents=[_doc_response(d) for d in docs], total=len(docs))


@router.get("/documents/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.user_id == user.id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_response(doc)


@router.delete("/documents/{doc_id}", status_code=204)
async def delete_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.user_id == user.id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    rag = RAGService()
    await rag.delete_document(str(doc_id), str(user.id))

    await db.delete(doc)
    await db.commit()


@router.get("/search", response_model=RagSearchResponse)
async def search_rag(
    query: str,
    top_k: int = 4,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rag = RAGService()
    results = await rag.retrieve(query, user_id=str(user.id), top_k=top_k)
    return RagSearchResponse(
        query=query,
        results=[SourceCitation(text=r["text"], score=r["score"]) for r in results],
        total=len(results),
    )


# ── Background task ────────────────────────────────────────────────────

async def process_document_task(doc_id: str, storage_dir: str):
    """Process a document: extract text → chunk → embed → store."""
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Document).where(Document.id == doc_id))
        doc = result.scalar_one_or_none()
        if not doc:
            return

        doc.status = DocumentStatus.PROCESSING
        await db.commit()

        try:
            # Read file
            full_path = f"{storage_dir}/{doc.storage_path}"
            with open(full_path, "r", errors="ignore") as f:
                text = f.read()

            # Ingest
            rag = RAGService()
            chunks = await rag.ingest_text(text, document_id=str(doc.id), user_id=str(doc.user_id))

            doc.chunk_count = len(chunks)
            doc.status = DocumentStatus.DONE
            doc.processed_at = datetime.utcnow()
        except Exception as exc:
            doc.status = DocumentStatus.FAILED
            doc.error_message = str(exc)

        await db.commit()


def _doc_response(doc: Document) -> DocumentResponse:
    return DocumentResponse(
        id=str(doc.id),
        filename=doc.filename,
        file_type=doc.file_type,
        file_size_bytes=doc.file_size_bytes,
        chunk_count=doc.chunk_count,
        status=doc.status.value,
        error_message=doc.error_message,
        created_at=doc.created_at,
        processed_at=doc.processed_at,
    )