from flask import Blueprint, request, jsonify
from openai import OpenAI
from app.config import config
from app.services.embedder import embed_query
from app.services import vector_store
from app.utils.validators import validate_query

search_bp = Blueprint("search", __name__)

_client = OpenAI(api_key=config.OPENROUTER_API_KEY, base_url=config.OPENROUTER_BASE_URL)


def _truncate(text: str) -> str:
    """Truncate chunk to MAX_CHUNK_CHARS to cap tokens sent to the LLM."""
    if len(text) <= config.MAX_CHUNK_CHARS:
        return text
    # Cut at last sentence boundary within the limit
    truncated = text[: config.MAX_CHUNK_CHARS]
    last_stop = max(truncated.rfind("."), truncated.rfind("!"), truncated.rfind("?"))
    return truncated[: last_stop + 1] if last_stop != -1 else truncated


@search_bp.route("/search", methods=["POST"])
def search():
    body  = request.get_json(silent=True) or {}
    query = body.get("query", "")
    top_k = body.get("top_k", config.TOP_K_RESULTS)

    if isinstance(top_k, float):
        top_k = int(top_k)

    error = validate_query(query, top_k)
    if error:
        return jsonify({"error": error}), 400

    vec     = embed_query(query)
    results = vector_store.search(vec, top_k)

    if not results:
        return jsonify({"results": [], "total": 0, "message": "No documents indexed yet."})

    return jsonify({
        "results": [{"text": r["text"], "source": r["source"], "score": r["score"]} for r in results],
        "total": len(results),
    })


@search_bp.route("/chat", methods=["POST"])
def chat():
    body  = request.get_json(silent=True) or {}
    query = body.get("query", "")
    top_k = body.get("top_k", config.TOP_K_RESULTS)

    if isinstance(top_k, float):
        top_k = int(top_k)

    error = validate_query(query, top_k)
    if error:
        return jsonify({"error": error}), 400

    vec     = embed_query(query)
    results = vector_store.search(vec, top_k)

    if not results:
        return jsonify({"answer": "No documents are indexed yet. Please upload a document first.", "sources": []})

    # ── Cost Optimization: truncate each chunk before building the prompt ──
    context = "\n\n".join(
        f"[{r['source']}]\n{_truncate(r['text'])}" for r in results
    )

    response = _client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. Answer the user's question using ONLY "
                    "the provided context. If the answer is not in the context, say so."
                ),
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {query}",
            },
        ],
        max_tokens=512,
        temperature=0.2,
    )

    answer  = response.choices[0].message.content.strip()
    sources = sorted(set(r["source"] for r in results))
    return jsonify({"answer": answer, "sources": sources})
