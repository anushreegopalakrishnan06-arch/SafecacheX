from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.rag import DocumentResponse, ChunkRetrievalResult
from app.services.rag.knowledge_store import knowledge_store
from app.services.query.embedding import embedding_service
from app.services.gateway.auth_service import get_optional_user, require_admin_access
from app.services.gateway.workspace_auth import verify_workspace_access
from app.models.entities import User, Tenant, SourceDocument

router = APIRouter()


def _resolve_tenant_ids(db: Session, tenant_id: Optional[str]) -> Optional[str]:
    if not tenant_id or tenant_id == "all":
        return None
    t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
    return t.id if t else tenant_id


@router.get("/documents", response_model=List[DocumentResponse], summary="List source knowledge documents")
def list_documents(
    tenant_id: Optional[str] = Query(None, description="Optional tenant ID or name; omit or 'all' to list all"),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(require_admin_access),
):
    resolved = _resolve_tenant_ids(db, tenant_id)
    docs = knowledge_store.list_documents(db, tenant_id=resolved)
    # Also match by raw name if stored under raw tenant name prior to tenant provisioning
    if tenant_id and tenant_id != "all" and resolved != tenant_id:
        extra = knowledge_store.list_documents(db, tenant_id=tenant_id)
        seen = {d.id for d in docs}
        for d in extra:
            if d.id not in seen:
                docs.append(d)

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
    request: Request,
    file: UploadFile = File(...),
    tenant_id: str = Form("default-tenant"),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    resolved_tenant = _resolve_tenant_ids(db, tenant_id) or tenant_id
    verify_workspace_access(
        db,
        resolved_tenant,
        request=request,
        user=user,
        allow_widget_key=False,
        force_secret_when_admin_locked=True,
    )

    content_bytes = await file.read()
    if not content_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    filename = file.filename or "uploaded_document.txt"
    file_type = "pdf" if filename.lower().endswith(".pdf") else "txt"

    doc = knowledge_store.ingest_document(
        db=db,
        tenant_id=resolved_tenant,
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


@router.delete("/documents/{doc_id}", summary="Delete a source document from the Knowledge Base")
def delete_document(
    doc_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    doc = db.query(SourceDocument).filter(SourceDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    verify_workspace_access(
        db,
        doc.tenant_id,
        request=request,
        user=user,
        allow_widget_key=False,
        force_secret_when_admin_locked=True,
    )
    knowledge_store.delete_document(db, doc_id)
    return {"status": "deleted", "document_id": doc_id}


@router.post("/search", response_model=List[ChunkRetrievalResult], summary="Semantic search in knowledge base")
def search_knowledge(
    query: str = Query(..., min_length=1),
    tenant_id: str = Query("default-tenant"),
    top_k: int = Query(3, ge=1, le=10),
    min_relevance: float = Query(0.45, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(require_admin_access),
):
    emb = embedding_service.get_embedding(query)
    resolved = _resolve_tenant_ids(db, tenant_id) or tenant_id
    chunks = knowledge_store.retrieve_context(
        query_embedding=emb,
        tenant_id=resolved,
        top_k=top_k,
        min_relevance=min_relevance,
    )
    if not chunks and resolved != tenant_id:
        chunks = knowledge_store.retrieve_context(
            query_embedding=emb,
            tenant_id=tenant_id,
            top_k=top_k,
            min_relevance=min_relevance,
        )
    return chunks
