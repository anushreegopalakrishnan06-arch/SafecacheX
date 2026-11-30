from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.rag import DocumentResponse, ChunkRetrievalResult
from app.services.rag.knowledge_store import knowledge_store
from app.services.query.embedding import embedding_service
from app.services.gateway.auth_service import get_optional_user
from app.models.entities import User

router = APIRouter()


@router.get("/documents", response_model=List[DocumentResponse], summary="List all source knowledge documents")
def list_documents(
    tenant_id: Optional[str] = "default-tenant",
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    eff_tenant = tenant_id or (user.tenant_id if user else "default-tenant")
    docs = knowledge_store.list_documents(db, tenant_id=eff_tenant)
    return [
        DocumentResponse(
            id=d.id,
            tenant_id=d.tenant_id,
            title=d.filename,
            content_type=d.file_type,
            current_version=d.current_version,
            content_hash=d.content_hash,
            is_active=True,
            total_chunks=d.chunk_count,
            created_at=d.created_at,
            updated_at=d.updated_at,
        )
        for d in docs
    ]


@router.post("/upload", response_model=DocumentResponse, summary="Upload and index source document for RAG")
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: str = Form("default-tenant"),
    db: Session = Depends(get_db),
):
    content_bytes = await file.read()
    if not content_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    filename = file.filename or "uploaded_document.txt"
    file_type = "pdf" if filename.lower().endswith(".pdf") else "txt"

    doc = knowledge_store.ingest_document(
        db=db,
        tenant_id=tenant_id,
        filename=filename,
        content_bytes=content_bytes,
        file_type=file_type,
    )

    return DocumentResponse(
        id=doc.id,
        tenant_id=doc.tenant_id,
        title=doc.filename,
        content_type=doc.file_type,
        current_version=doc.current_version,
        content_hash=doc.content_hash,
        is_active=True,
        total_chunks=doc.chunk_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.post("/search", response_model=List[ChunkRetrievalResult], summary="Semantic search in knowledge base")
def search_knowledge(
    query: str = Query(..., min_length=1),
    tenant_id: str = Query("default-tenant"),
    top_k: int = Query(3, ge=1, le=10),
    min_relevance: float = Query(0.45, ge=0.0, le=1.0),
):
    emb = embedding_service.get_embedding(query)
    return knowledge_store.retrieve_context(
        query_embedding=emb,
        tenant_id=tenant_id,
        top_k=top_k,
        min_relevance=min_relevance,
    )
