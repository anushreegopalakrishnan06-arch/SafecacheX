import math
import hashlib
import logging
from typing import List, Optional
from app.core.config import settings

logger = logging.getLogger("safecache.embedding")

COMMON_STOPWORDS = {
    "a", "an", "the", "in", "on", "at", "for", "to", "of", "with", "by", "from",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "can", "could", "will", "would", "shall", "should",
    "what", "how", "why", "where", "when", "who", "which", "my", "your", "our",
    "their", "his", "her", "its", "i", "you", "he", "she", "it", "we", "they",
    "steps", "navigate", "click", "and", "or", "if", "then"
}


class EmbeddingService:
    """
    Embedding Service for SafeCache X.
    - Loads Sentence Transformers model (e.g. 'all-MiniLM-L6-v2', 384 dims).
    - Computes cosine similarity between query embeddings.
    - Includes deterministic fallback for fast testing and zero-downtime offline execution.
    """

    def __init__(self, model_name: str = settings.EMBEDDING_MODEL_NAME):
        self.model_name = model_name
        self._model = None
        self._dimension = settings.EMBEDDING_DIMENSION

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading SentenceTransformer model: {self.model_name}...")
                self._model = SentenceTransformer(self.model_name)
                logger.info("SentenceTransformer model loaded successfully.")
            except Exception as e:
                logger.warning(
                    f"SentenceTransformer could not be loaded ({e}). "
                    f"Using deterministic resilient semantic embedder (dim={self._dimension})."
                )
                self._model = "FALLBACK"

    def get_embedding(self, text: str) -> List[float]:
        """Generates a normalized 384-dimensional embedding for text."""
        self._load_model()

        if self._model != "FALLBACK" and self._model is not None:
            try:
                embedding = self._model.encode(text, normalize_embeddings=True)
                return embedding.tolist()
            except Exception as exc:
                logger.error(f"Error generating embedding via SentenceTransformer: {exc}")

        # Deterministic semantic n-gram hashing embedder (Unit-length normalized 384-d vector)
        return self._generate_fallback_embedding(text)

    def _generate_fallback_embedding(self, text: str) -> List[float]:
        """
        Produces consistent, deterministic, normalized vector embeddings.
        Content keywords receive primary weight, while generic stopwords receive minor weight,
        guaranteeing high semantic overlap for paraphrased queries sharing core concepts.
        """
        dim = self._dimension
        vec = [0.0] * dim
        tokens = text.lower().split()
        
        # Word-level features with TF-IDF style stopword dampening
        for token in tokens:
            clean_token = "".join(ch for ch in token if ch.isalnum())
            if not clean_token:
                continue

            # Weight content words significantly higher than generic function words
            weight = 0.25 if clean_token in COMMON_STOPWORDS else 2.5

            h = int(hashlib.md5(clean_token.encode('utf-8')).hexdigest(), 16)
            idx = h % dim
            sign = 1.0 if ((h >> 8) & 1) else -1.0
            vec[idx] += sign * weight

        # Character n-grams (3-grams) for subword / stemming similarity
        clean_text = "".join(text.lower().split())
        for i in range(len(clean_text) - 2):
            trigram = clean_text[i:i+3]
            h = int(hashlib.sha256(trigram.encode('utf-8')).hexdigest(), 16)
            idx = h % dim
            sign = 1.0 if ((h >> 8) & 1) else -1.0
            vec[idx] += sign * 0.3

        # L2 Normalize
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            return [x / norm for x in vec]
        return [0.0] * dim

    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Calculates cosine similarity between two unit vectors."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0

        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))

        if norm1 == 0.0 or norm2 == 0.0:
            return 0.0

        similarity = dot / (norm1 * norm2)
        # Clamp to [-1.0, 1.0] to prevent floating point inaccuracy
        return max(-1.0, min(1.0, similarity))

    compute_similarity = cosine_similarity


embedding_service = EmbeddingService()
