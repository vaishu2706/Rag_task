import numpy as np
from sentence_transformers import SentenceTransformer

_model = None


def _get_model() -> SentenceTransformer:
from typing import List
from sentence_transformers import SentenceTransformer

# Reuse the same model already downloaded for semantic chunking
_model: SentenceTransformer = None


def _get_model() -> SentenceTransformer:
    """Lazy-load the local sentence-transformer model for embeddings."""
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


<<<<<<< HEAD
def embed_texts(texts: list[str]) -> np.ndarray:
    return _get_model().encode(texts, show_progress_bar=False, normalize_embeddings=True)


def embed_query(query: str) -> np.ndarray:
    return _get_model().encode([query], show_progress_bar=False, normalize_embeddings=True)[0]
=======
def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Generate embeddings for a list of text strings using the local
    sentence-transformers model (all-MiniLM-L6-v2).

    Args:
        texts: List of strings to embed.

    Returns:
        List of embedding vectors (list of floats), same order as input.
    """
    if not texts:
        return []
    model = _get_model()
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return embeddings.tolist()


def embed_query(query: str) -> List[float]:
    """
    Generate a single embedding for a search query.

    Args:
        query: The search query string.

    Returns:
        Embedding vector as a list of floats.
    """
    return embed_texts([query])[0]
>>>>>>> c5c01522fa4a6fcf8506b02f1a5a1a9bdbc5bc1f
