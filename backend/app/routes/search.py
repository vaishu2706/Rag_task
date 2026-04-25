import httpx
from flask import Blueprint, request, jsonify
from openai import OpenAI
from app.services import embed_query, search
from app.config import config

search_bp = Blueprint("search", __name__)

_client: OpenAI = None


def _get_client() -> OpenAI:
    """
    Lazy-initialize OpenRouter client with an explicit httpx.Client
    to prevent the 'proxies' argument conflict in newer httpx versions.
    """
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=config.OPENROUTER_API_KEY,
            base_url=config.OPENROUTER_BASE_URL,
            http_client=httpx.Client(),
        )
    return _client


@search_bp.route("/search", methods=["POST"])
def semantic_search():
    """
    POST /api/search
    Body: { "query": "your question here", "top_k": 5 }

    Performs semantic search over indexed documents.
    Returns top matching chunks with source and similarity score.
    """
    body  = request.get_json(silent=True) or {}
    query = (body.get("query") or "").strip()

    if not query:
        return jsonify({"error": "Field 'query' is required and cannot be empty."}), 400

    if len(query) > 2000:
        return jsonify({"error": "Query exceeds 2000 character limit."}), 400

    top_k = body.get("top_k", config.TOP_K_RESULTS)
    if not isinstance(top_k, int) or not (1 <= top_k <= 20):
        return jsonify({"error": "'top_k' must be an integer between 1 and 20."}), 400

    try:
        query_vec = embed_query(query)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502

    results = search(query_vec, top_k=top_k)

    if not results:
        return jsonify({"results": [], "message": "No documents indexed yet. Please upload files first."}), 200

    return jsonify({"results": results, "total": len(results)}), 200


@search_bp.route("/chat", methods=["POST"])
def chat():
    """
    POST /api/chat
    Body: { "query": "your question", "top_k": 5 }

    RAG pipeline:
        1. Embed the query
        2. Retrieve top-k relevant chunks
        3. Build a context-aware prompt
        4. Call OpenRouter LLM with retrieved context

    Returns JSON with the AI answer and source references.
    """
    body  = request.get_json(silent=True) or {}
    query = (body.get("query") or "").strip()

    if not query:
        return jsonify({"error": "Field 'query' is required and cannot be empty."}), 400

    if len(query) > 2000:
        return jsonify({"error": "Query exceeds 2000 character limit."}), 400

    top_k = body.get("top_k", config.TOP_K_RESULTS)
    if not isinstance(top_k, int) or not (1 <= top_k <= 20):
        return jsonify({"error": "'top_k' must be an integer between 1 and 20."}), 400

    # Step 1 & 2 — Embed + Retrieve
    try:
        query_vec = embed_query(query)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502

    results = search(query_vec, top_k=top_k)

    if not results:
        return jsonify({
            "answer": "No documents have been indexed yet. Please upload files first.",
            "sources": [],
        }), 200

    # Step 3 — Build context prompt
    context = "\n\n---\n\n".join(
        f"[Source: {r['source']}]\n{r['text']}" for r in results
    )

    system_prompt = (
        "You are a helpful assistant. Answer the user's question using ONLY the provided context. "
        "If the answer is not in the context, say 'I don't have enough information to answer that.' "
        "Be concise and accurate."
    )

    # Step 4 — LLM call
    try:
        response = _get_client().chat.completions.create(
            model=config.CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": f"Context:\n{context}\n\nQuestion: {query}"},
            ],
            temperature=0.2,
        )
        answer = response.choices[0].message.content.strip()
    except Exception as e:
        return jsonify({"error": f"LLM call failed: {e}"}), 502

    sources = list({r["source"] for r in results})

    return jsonify({"answer": answer, "sources": sources}), 200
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
