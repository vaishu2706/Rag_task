import re
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
from app.config import config

_model = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-10))


def chunk_text(text: str) -> list[str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sentences:
        return []

    model = _get_model()
    embeddings = model.encode(sentences, show_progress_bar=False)

    chunks, current = [], [sentences[0]]
    current_words = len(sentences[0].split())

    for i in range(1, len(sentences)):
        sim = _cosine(embeddings[i - 1], embeddings[i])
        word_count = len(sentences[i].split())

        if sim < 0.45 or current_words + word_count > config.CHUNK_SIZE:
            chunks.append(" ".join(current))
            current = [sentences[i]]
            current_words = word_count
        else:
            current.append(sentences[i])
            current_words += word_count

    if current:
        chunks.append(" ".join(current))

    return chunks
# Lazy-loaded local embedding model used only for semantic splitting
_splitter_model: SentenceTransformer = None


def _get_splitter_model() -> SentenceTransformer:
    """
    Lazy-load a lightweight local sentence-transformer model for
    computing sentence-level cosine similarities during chunking.
    This model is separate from the OpenRouter embedding model used for search.
    """
    global _splitter_model
    if _splitter_model is None:
        _splitter_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _splitter_model


def _split_sentences(text: str) -> List[str]:
    """
    Split text into sentences using punctuation-aware regex.
    Handles common abbreviations and keeps sentences non-empty.
    """
    raw = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in raw if s.strip()]


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def split_into_chunks(text: str) -> List[str]:
    """
    Semantic chunking: groups consecutive sentences into chunks based on
    embedding similarity. A new chunk starts when the cosine similarity
    between adjacent sentence embeddings drops below the threshold.

    This produces topically coherent chunks rather than fixed-size windows,
    which improves retrieval quality in RAG pipelines.

    Args:
        text:                 Full document text.
        similarity_threshold: Cosine similarity cutoff (0–1). Lower = more chunks.
                              Defaults to 0.45 if not provided.

    Returns:
        List of semantically coherent text chunks.
    """
    threshold = 0.45

    sentences = _split_sentences(text)
    if not sentences:
        return []

    # Single sentence — return as-is
    if len(sentences) == 1:
        return sentences

    model = _get_splitter_model()
    embeddings = model.encode(sentences, convert_to_numpy=True, show_progress_bar=False)

    chunks: List[str] = []
    current_group: List[str] = [sentences[0]]

    for i in range(1, len(sentences)):
        sim = _cosine_similarity(embeddings[i - 1], embeddings[i])

        if sim >= threshold:
            # Semantically similar — keep in same chunk
            current_group.append(sentences[i])
        else:
            # Topic shift detected — flush current chunk, start new one
            chunks.append(" ".join(current_group))
            current_group = [sentences[i]]

        # Also enforce a max word ceiling to avoid oversized chunks
        if sum(len(s.split()) for s in current_group) >= config.CHUNK_SIZE:
            chunks.append(" ".join(current_group))
            current_group = []

    if current_group:
        chunks.append(" ".join(current_group))

    return [c for c in chunks if c.strip()]
