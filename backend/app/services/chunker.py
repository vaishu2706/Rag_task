import re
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
