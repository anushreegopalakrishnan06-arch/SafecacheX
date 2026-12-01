import os
import json
import logging
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.services.query.embedding import embedding_service

logger = logging.getLogger("safecache.vector_store")


class VectorStore:
    """
    Vector Database Interface for SafeCache X.
    - Connects to ChromaDB for production vector search.
    - Includes a built-in persistent disk-backed fallback for zero-downtime resilient operation.
    """

    def __init__(self, persist_dir: str = settings.CHROMA_PERSIST_DIR):
        self.persist_dir = persist_dir
        os.makedirs(persist_dir, exist_ok=True)
        self.collection_name = "safecache_entries"
        self._chroma_client = None
        self._chroma_collection = None
        self._fallback_index_path = os.path.join(persist_dir, "index.json")
        self._init_backend()

    def _init_backend(self):
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
            logger.info(f"Connecting to ChromaDB at {self.persist_dir}...")
            self._chroma_client = chromadb.PersistentClient(path=self.persist_dir)
            self._chroma_collection = self._chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("ChromaDB vector store connected successfully.")
        except BaseException as exc:
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
            logger.warning(f"ChromaDB not initialized ({exc}). Operating with persistent fallback vector index.")
            self._chroma_client = None
            self._chroma_collection = None

    def _load_fallback_index(self) -> Dict[str, Dict[str, Any]]:
        if os.path.exists(self._fallback_index_path):
            try:
                with open(self._fallback_index_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_fallback_index(self, data: Dict[str, Dict[str, Any]]):
        with open(self._fallback_index_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def add(
        self,
        vector_id: str,
        embedding: List[float],
        document: str,
        metadata: Dict[str, Any],
    ):
        """Stores a vector with metadata and document text."""
        if self._chroma_collection is not None:
            try:
                # ChromaDB requires primitive metadata values
                clean_meta = {
                    k: (str(v) if not isinstance(v, (str, int, float, bool)) else v)
                    for k, v in metadata.items()
                }
                self._chroma_collection.upsert(
                    ids=[vector_id],
                    embeddings=[embedding],
                    documents=[document],
                    metadatas=[clean_meta],
                )
                return
            except Exception as e:
                logger.error(f"ChromaDB upsert error: {e}. Falling back to persistent index.")

        # Fallback disk-backed persistent index
        index = self._load_fallback_index()
        index[vector_id] = {
            "id": vector_id,
            "embedding": embedding,
            "document": document,
            "metadata": metadata,
        }
        self._save_fallback_index(index)

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        tenant_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieves top_k nearest vector neighbors.
        Returns list of dicts: {"vector_id", "similarity", "document", "metadata"}
        """
        if self._chroma_collection is not None:
            try:
                where_filter = {"tenant_id": tenant_id} if tenant_id else None
                results = self._chroma_collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where=where_filter,
                )
                candidates = []
                if results and "ids" in results and results["ids"]:
                    ids = results["ids"][0]
                    docs = results["documents"][0] if "documents" in results and results["documents"] else [""] * len(ids)
                    metas = results["metadatas"][0] if "metadatas" in results and results["metadatas"] else [{}] * len(ids)
                    distances = results["distances"][0] if "distances" in results and results["distances"] else [0.0] * len(ids)

                    for vid, doc, meta, dist in zip(ids, docs, metas, distances):
                        # In ChromaDB with cosine space, distance = 1 - similarity
                        sim = max(0.0, min(1.0, 1.0 - dist))
                        candidates.append({
                            "vector_id": vid,
                            "similarity": round(sim, 4),
                            "document": doc,
                            "metadata": meta,
                        })
                return candidates
            except Exception as e:
                logger.error(f"ChromaDB search error: {e}. Querying persistent index.")

        # Fallback exact cosine calculation
        index = self._load_fallback_index()
        candidates = []
        for vid, item in index.items():
            meta = item.get("metadata", {})
            if tenant_id and meta.get("tenant_id") != tenant_id:
                continue

            emb = item.get("embedding", [])
            sim = embedding_service.cosine_similarity(query_embedding, emb)
            candidates.append({
                "vector_id": vid,
                "similarity": round(sim, 4),
                "document": item.get("document", ""),
                "metadata": meta,
            })

        # Sort descending by similarity score
        candidates.sort(key=lambda x: x["similarity"], reverse=True)
        return candidates[:top_k]

    def delete(self, vector_id: str):
        """Removes an entry from the vector database."""
        if self._chroma_collection is not None:
            try:
                self._chroma_collection.delete(ids=[vector_id])
            except Exception as e:
                logger.error(f"ChromaDB delete error: {e}")

        index = self._load_fallback_index()
        if vector_id in index:
            del index[vector_id]
            self._save_fallback_index(index)

    def count(self, tenant_id: Optional[str] = None) -> int:
        """Returns total vector count."""
        if self._chroma_collection is not None:
            try:
                return self._chroma_collection.count()
            except Exception:
                pass
        index = self._load_fallback_index()
        if tenant_id:
            return sum(1 for item in index.values() if item.get("metadata", {}).get("tenant_id") == tenant_id)
        return len(index)

    def clear(self):
        """Resets the vector database for testing or cache purge."""
        if self._chroma_client is not None:
            try:
                self._chroma_client.delete_collection(self.collection_name)
                self._chroma_collection = self._chroma_client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception:
                pass
        self._save_fallback_index({})


vector_store = VectorStore()
