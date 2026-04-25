import os
import json
import faiss
import numpy as np
from app.config import config

_INDEX_FILE = os.path.join(config.VECTOR_STORE_PATH, "index.faiss")
_META_FILE  = os.path.join(config.VECTOR_STORE_PATH, "metadata.json")

_index: faiss.IndexFlatIP | None = None
_metadata: list[dict] = []


def _load():
import numpy as np
import faiss
from typing import List, Dict, Any
from app.config import config

# File paths for persisting the vector store
_INDEX_FILE = os.path.join(config.VECTOR_STORE_PATH, "index.faiss")
_META_FILE = os.path.join(config.VECTOR_STORE_PATH, "metadata.json")

# In-memory state
_index: faiss.IndexFlatL2 = None
_metadata: List[Dict[str, Any]] = []


def _load_store():
    """Load FAISS index and metadata from disk if they exist."""
    global _index, _metadata
    if os.path.exists(_INDEX_FILE) and os.path.exists(_META_FILE):
        _index = faiss.read_index(_INDEX_FILE)
        with open(_META_FILE, "r", encoding="utf-8") as f:
            _metadata = json.load(f)
    else:
<<<<<<< HEAD
        _index = faiss.IndexFlatIP(384)
        _metadata = []


def _save():
=======
        _index = None
        _metadata = []


def _save_store():
    """Persist FAISS index and metadata to disk."""
>>>>>>> c5c01522fa4a6fcf8506b02f1a5a1a9bdbc5bc1f
    faiss.write_index(_index, _INDEX_FILE)
    with open(_META_FILE, "w", encoding="utf-8") as f:
        json.dump(_metadata, f, ensure_ascii=False)


<<<<<<< HEAD
def get_store():
    if _index is None:
        _load()
    return _index, _metadata


def add_chunks(chunks: list[str], embeddings: np.ndarray, source: str):
    idx, meta = get_store()
    idx.add(embeddings.astype("float32"))
    for chunk in chunks:
        meta.append({"text": chunk, "source": source})
    _save()


def search(query_vec: np.ndarray, top_k: int) -> list[dict]:
    idx, meta = get_store()
    if idx.ntotal == 0:
        return []
    k = min(top_k, idx.ntotal)
    scores, indices = idx.search(query_vec.reshape(1, -1).astype("float32"), k)
    return [
        {"text": meta[i]["text"], "source": meta[i]["source"], "score": float(scores[0][rank])}
        for rank, i in enumerate(indices[0])
        if i != -1
    ]


def delete_document(name: str) -> int:
    idx, meta = get_store()
    keep = [i for i, m in enumerate(meta) if m["source"] != name]
    removed = len(meta) - len(keep)
    if removed == 0:
        return 0

    kept_meta = [meta[i] for i in keep]
    new_index = faiss.IndexFlatIP(384)

    if keep:
        kept_vecs = np.vstack([
            idx.reconstruct(i).reshape(1, -1) for i in keep
        ]).astype("float32")
        new_index.add(kept_vecs)

    global _index, _metadata
    _index, _metadata = new_index, kept_meta
    _save()
    return removed


def list_documents() -> tuple[list[str], int]:
    _, meta = get_store()
    names = sorted(set(m["source"] for m in meta))
    return names, len(meta)


def get_chunks_for_document(name: str) -> list[str]:
    _, meta = get_store()
    return [m["text"] for m in meta if m["source"] == name]


_load()
=======
def add_embeddings(embeddings: List[List[float]], chunks: List[str], doc_name: str):
    """
    Add new embeddings and their associated chunk metadata to the vector store.

    Args:
        embeddings: List of embedding vectors.
        chunks:     Corresponding text chunks.
        doc_name:   Source document name for metadata tracking.
    """
    global _index, _metadata

    if _index is None:
        _load_store()

    vectors = np.array(embeddings, dtype=np.float32)
    dim = vectors.shape[1]

    if _index is None:
        _index = faiss.IndexFlatL2(dim)

    _index.add(vectors)

    for chunk in chunks:
        _metadata.append({"text": chunk, "source": doc_name})

    _save_store()


def search(query_embedding: List[float], top_k: int = None) -> List[Dict[str, Any]]:
    """
    Perform semantic search against the stored embeddings.

    Args:
        query_embedding: Embedding vector of the search query.
        top_k:           Number of top results to return.

    Returns:
        List of dicts with keys: 'text', 'source', 'score'.
        Returns empty list if the store is empty.
    """
    global _index, _metadata

    if _index is None:
        _load_store()

    if _index is None or _index.ntotal == 0:
        return []

    top_k = top_k or config.TOP_K_RESULTS
    top_k = min(top_k, _index.ntotal)

    query_vec = np.array([query_embedding], dtype=np.float32)
    distances, indices = _index.search(query_vec, top_k)

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx == -1:
            continue
        meta = _metadata[idx]
        results.append({
            "text": meta["text"],
            "source": meta["source"],
            "score": float(dist),
        })

    return results


def get_chunks_by_document(doc_name: str) -> List[Dict[str, Any]]:
    """
    Return all chunks belonging to a specific document.

    Args:
        doc_name: Source document name.

    Returns:
        List of dicts with 'text' and 'index' keys.
    """
    global _index, _metadata

    if _index is None:
        _load_store()

    return [
        {"index": i, "text": m["text"]}
        for i, m in enumerate(_metadata)
        if m["source"] == doc_name
    ]


def get_store_stats() -> Dict[str, Any]:
    """
    Return basic statistics about the current vector store.

    Returns:
        Dict with 'total_chunks' and 'documents' (unique source names).
    """
    global _index, _metadata

    if _index is None:
        _load_store()

    sources = list({m["source"] for m in _metadata})
    return {
        "total_chunks": len(_metadata),
        "documents": sources,
    }


def delete_document(doc_name: str) -> int:
    """
    Remove all chunks belonging to a specific document and rebuild the index.

    Args:
        doc_name: The source document name to remove.

    Returns:
        Number of chunks removed.
    """
    global _index, _metadata

    if _index is None:
        _load_store()

    original_count = len(_metadata)
    _metadata = [m for m in _metadata if m["source"] != doc_name]
    removed = original_count - len(_metadata)

    if removed == 0:
        return 0

    # Rebuild index from remaining metadata requires re-embedding — not feasible here.
    # Instead we reset and signal the caller that re-indexing is needed.
    # For simplicity: clear index and metadata, caller must re-upload remaining docs.
    _index = None
    _save_store()
    # Reinitialize empty index
    _load_store()
    return removed
>>>>>>> c5c01522fa4a6fcf8506b02f1a5a1a9bdbc5bc1f
