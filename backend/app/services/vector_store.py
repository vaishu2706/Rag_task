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
    global _index, _metadata
    if os.path.exists(_INDEX_FILE) and os.path.exists(_META_FILE):
        _index = faiss.read_index(_INDEX_FILE)
        with open(_META_FILE, "r", encoding="utf-8") as f:
            _metadata = json.load(f)
    else:
        _index = faiss.IndexFlatIP(384)
        _metadata = []


def _save():
    faiss.write_index(_index, _INDEX_FILE)
    with open(_META_FILE, "w", encoding="utf-8") as f:
        json.dump(_metadata, f, ensure_ascii=False)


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
