import io
import os
import json
import uuid
import hashlib
import datetime
import logging
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

import pypdf
from app.core.config import settings
from app.models.entities import SourceDocument, DocumentVersion, CacheEntry
from app.schemas.rag import ChunkRetrievalResult, DocumentResponse
from app.services.query.embedding import embedding_service

logger = logging.getLogger("safecache.knowledge_store")


class KnowledgeStore:
    """
    Module 9: RAG / Knowledge Retrieval Service.
    - Manages versioned source documents (PDF, TXT, Markdown).
    - Performs semantic chunking and embedding.
    - Indexes chunks into ChromaDB knowledge collection.
    - Retrieves top-k contextual chunks for LLM answer generation and verification.
    """

    def __init__(self, collection_name: str = "safecache_knowledge_chunks"):
        self.collection_name = collection_name
        self.persist_directory = settings.CHROMA_PERSIST_DIR
        self.fallback_file = os.path.join(self.persist_directory, "knowledge_index.json")
        os.makedirs(self.persist_directory, exist_ok=True)

        self._chroma_client = None
        self._chroma_collection = None
        self._init_chroma()

    def _init_chroma(self):
        try:
            import chromadb
            self._chroma_client = chromadb.PersistentClient(path=self.persist_directory)
            self._chroma_collection = self._chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"KnowledgeStore: Connected to ChromaDB collection '{self.collection_name}'")
        except BaseException as e:
            if isinstance(e, (KeyboardInterrupt, SystemExit)):
                raise
            logger.warning(f"KnowledgeStore: ChromaDB init error ({e}). Using persistent fallback file.")
            self._chroma_client = None
            self._chroma_collection = None

    def _load_fallback(self) -> Dict[str, Any]:
        if os.path.exists(self.fallback_file):
            try:
                with open(self.fallback_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_fallback(self, data: Dict[str, Any]):
        try:
            with open(self.fallback_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to persist fallback knowledge index: {e}")

    def extract_text(self, content_bytes: bytes, file_type: str) -> str:
        """Extracts plain text from PDF or raw text/markdown bytes."""
        if file_type.lower() == "pdf":
            try:
                reader = pypdf.PdfReader(io.BytesIO(content_bytes))
                text_parts = []
                for idx, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text.strip())
                return "\n\n".join(text_parts)
            except Exception as e:
                logger.error(f"PDF extraction error: {e}")
                return content_bytes.decode("utf-8", errors="ignore")
        return content_bytes.decode("utf-8", errors="ignore")

    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
        """Splits document text into overlapping semantic chunks."""
        cleaned = " ".join(text.split())
        if not cleaned:
            return []

        chunks = []
        start = 0
        while start < len(cleaned):
            end = min(start + chunk_size, len(cleaned))
            # Try to snap to sentence or word boundary
            if end < len(cleaned):
                last_period = cleaned.rfind(". ", start, end)
                if last_period != -1 and last_period > start + (chunk_size // 2):
                    end = last_period + 1
                else:
                    last_space = cleaned.rfind(" ", start, end)
                    if last_space != -1 and last_space > start + (chunk_size // 2):
                        end = last_space

            chunk = cleaned[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end >= len(cleaned):
                break
            next_start = max(start + 1, end - overlap)
            if next_start < len(cleaned) and cleaned[next_start - 1] != " ":
                space_pos = cleaned.find(" ", next_start)
                if space_pos != -1 and space_pos + 1 < end:
                    next_start = space_pos + 1
            start = next_start

        return chunks

    def ingest_document(
        self,
        db: Session,
        tenant_id: str,
        filename: str,
        content_bytes: bytes,
        file_type: str = "txt",
    ) -> SourceDocument:
        """
        Parses, versions, chunks, embeds, and stores a document in DB and vector store.
        """
        extracted_text = self.extract_text(content_bytes, file_type)
        content_hash = hashlib.sha256(content_bytes).hexdigest()
        chunks = self.chunk_text(extracted_text)

        # Check existing document by filename and tenant
        stmt = select(SourceDocument).where(
            SourceDocument.filename == filename,
            SourceDocument.tenant_id == tenant_id,
        )
        existing_doc = db.execute(stmt).scalar_one_or_none()

        if existing_doc:
            # Check if content has changed
            if existing_doc.content_hash == content_hash:
                logger.info(f"Document '{filename}' already up to date with same hash. Skipping re-indexing.")
                return existing_doc

            # New version detected!
            new_version = existing_doc.current_version + 1
            existing_doc.current_version = new_version
            existing_doc.content_hash = content_hash
            existing_doc.file_size_bytes = len(content_bytes)
            existing_doc.chunk_count = len(chunks)
            existing_doc.updated_at = datetime.datetime.utcnow()

            # Record version history
            v_record = DocumentVersion(
                document_id=existing_doc.id,
                version_number=new_version,
                content_hash=content_hash,
                changelog=f"Updated to version {new_version} via document re-upload",
            )
            db.add(v_record)

            # Invalidate older cache entries dependent on previous versions!
            old_entries_stmt = select(CacheEntry).where(
                CacheEntry.source_document_id == existing_doc.id,
                CacheEntry.document_version < new_version,
            )
            old_entries = db.execute(old_entries_stmt).scalars().all()
            for entry in old_entries:
                entry.trust_status = "OUTDATED"
                logger.info(f"Marked cache entry {entry.id} as OUTDATED due to new document version v{new_version}")

            doc = existing_doc
        else:
            # New document
            doc_id = str(uuid.uuid4())
            doc = SourceDocument(
                id=doc_id,
                tenant_id=tenant_id,
                filename=filename,
                file_type=file_type,
                file_size_bytes=len(content_bytes),
                content_hash=content_hash,
                current_version=1,
                chunk_count=len(chunks),
                status="INDEXED",
            )
            db.add(doc)
            db.flush()

            v_record = DocumentVersion(
                document_id=doc.id,
                version_number=1,
                content_hash=content_hash,
                changelog="Initial document ingestion",
            )
            db.add(v_record)

        # Index chunks into vector store
        self._index_chunks(doc, chunks)

        db.commit()
        db.refresh(doc)
        logger.info(f"Ingested document '{filename}' (ID: {doc.id}, v{doc.current_version}) with {len(chunks)} chunks.")
        return doc

    def _index_chunks(self, doc: SourceDocument, chunks: List[str]):
        """Embeds and indexes chunks into ChromaDB / persistent index."""
        if not chunks:
            return

        fallback_data = self._load_fallback()

        for idx, chunk in enumerate(chunks):
            chunk_id = f"chunk_{doc.id[:8]}_{doc.current_version}_{idx}"
            emb = embedding_service.get_embedding(chunk)
            meta = {
                "chunk_id": chunk_id,
                "document_id": doc.id,
                "filename": doc.filename,
                "document_version": doc.current_version,
                "content_hash": doc.content_hash,
                "tenant_id": doc.tenant_id,
                "chunk_index": idx,
            }

            if self._chroma_collection is not None:
                try:
                    self._chroma_collection.add(
                        ids=[chunk_id],
                        embeddings=[emb],
                        documents=[chunk],
                        metadatas=[meta],
                    )
                except Exception as e:
                    logger.error(f"ChromaDB chunk add error: {e}")

            fallback_data[chunk_id] = {
                "id": chunk_id,
                "embedding": emb,
                "document": chunk,
                "metadata": meta,
            }

        self._save_fallback(fallback_data)

    def retrieve_context(
        self,
        query_embedding: List[float],
        tenant_id: str,
        top_k: int = 3,
        min_relevance: float = 0.45,
    ) -> List[ChunkRetrievalResult]:
        """
        Retrieves top_k context chunks matching query embedding for the tenant.
        """
        results: List[ChunkRetrievalResult] = []

        if self._chroma_collection is not None:
            try:
                where_filter = {"tenant_id": tenant_id}
                query_res = self._chroma_collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where=where_filter,
                )
                if query_res and "ids" in query_res and query_res["ids"]:
                    ids = query_res["ids"][0]
                    docs = query_res["documents"][0] if "documents" in query_res and query_res["documents"] else [""] * len(ids)
                    metas = query_res["metadatas"][0] if "metadatas" in query_res and query_res["metadatas"] else [{}] * len(ids)
                    distances = query_res["distances"][0] if "distances" in query_res and query_res["distances"] else [0.0] * len(ids)

                    for cid, text, meta, dist in zip(ids, docs, metas, distances):
                        sim = max(0.0, min(1.0, 1.0 - dist))
                        if sim >= min_relevance:
                            results.append(
                                ChunkRetrievalResult(
                                    chunk_id=cid,
                                    document_id=str(meta.get("document_id", "")),
                                    document_title=str(meta.get("filename", "")),
                                    document_version=int(meta.get("document_version", 1)),
                                    document_hash=str(meta.get("content_hash", "")),
                                    content=text,
                                    similarity_score=round(sim, 4),
                                    metadata=meta,
                                )
                            )
                if results:
                    return results
            except Exception as e:
                logger.warning(f"Knowledge ChromaDB search error: {e}. Checking fallback.")

        # Fallback index retrieval
        fallback_data = self._load_fallback()
        candidates = []
        for cid, item in fallback_data.items():
            meta = item.get("metadata", {})
            if meta.get("tenant_id") == tenant_id:
                emb = item.get("embedding", [])
                sim = embedding_service.cosine_similarity(query_embedding, emb)
                if sim >= min_relevance:
                    candidates.append({
                        "chunk_id": cid,
                        "document_id": str(meta.get("document_id", "")),
                        "document_title": str(meta.get("filename", "")),
                        "document_version": int(meta.get("document_version", 1)),
                        "document_hash": str(meta.get("content_hash", "")),
                        "content": item.get("document", ""),
                        "similarity_score": round(sim, 4),
                        "metadata": meta,
                    })

        candidates.sort(key=lambda x: x["similarity_score"], reverse=True)
        return [ChunkRetrievalResult(**c) for c in candidates[:top_k]]

    def list_documents(self, db: Session, tenant_id: Optional[str] = None) -> List[SourceDocument]:
        """Returns registered source documents (filtered by tenant if provided, or all)."""
        stmt = select(SourceDocument)
        if tenant_id and tenant_id != "all":
            stmt = stmt.where(SourceDocument.tenant_id == tenant_id)
        stmt = stmt.order_by(desc(SourceDocument.created_at))
        return list(db.execute(stmt).scalars().all())

    def delete_document(self, db: Session, doc_id: str) -> bool:
        """Deletes a source document and its chunks from DB and fallback index."""
        doc = db.query(SourceDocument).filter(SourceDocument.id == doc_id).first()
        if not doc:
            return False

        # Remove from fallback index
        fallback_data = self._load_fallback()
        keys_to_remove = [k for k, v in fallback_data.items() if v.get("metadata", {}).get("document_id") == doc_id]
        for k in keys_to_remove:
            fallback_data.pop(k, None)
        if keys_to_remove:
            self._save_fallback(fallback_data)

        # Remove from ChromaDB if initialized
        if self._chroma_collection is not None:
            try:
                self._chroma_collection.delete(where={"document_id": doc_id})
            except Exception as e:
                logger.warning(f"Failed deleting doc chunks from ChromaDB: {e}")

        db.delete(doc)
        db.commit()
        return True

    def clear(self):
        """Clears knowledge store for test cleanup."""
        if self._chroma_client is not None:
            try:
                self._chroma_client.delete_collection(self.collection_name)
                self._chroma_collection = self._chroma_client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception:
                pass
        self._save_fallback({})


knowledge_store = KnowledgeStore()
