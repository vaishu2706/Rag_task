from flask import Blueprint, request, jsonify
from app.services.extractor import extract_text
from app.services.chunker import chunk_text
from app.services.embedder import embed_texts
from app.services import vector_store
from app.utils.validators import validate_file
import os
from flask import Blueprint, request, jsonify
from app.utils.validators import validate_file, safe_filename, FileValidationError
from app.services import extract_text, split_into_chunks, embed_texts, add_embeddings, get_store_stats, delete_document, get_chunks_by_document
from app.config import config

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/upload", methods=["POST"])
<<<<<<< HEAD
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    f = request.files["file"]
    file_bytes = f.read()
    error = validate_file(f.filename, file_bytes)
    if error:
        return jsonify({"error": error}), 400

    text = extract_text(file_bytes, f.filename)
    if not text.strip():
        return jsonify({"error": "No text could be extracted from the file."}), 400

    chunks = chunk_text(text)
    if not chunks:
        return jsonify({"error": "No chunks produced."}), 400

    embeddings = embed_texts(chunks)
    vector_store.add_chunks(chunks, embeddings, f.filename)

    return jsonify({
        "filename": f.filename,
        "chunks_created": len(chunks),
        "characters_extracted": len(text),
    })
=======
def upload_file():
    """
    POST /api/upload
    Accepts a multipart/form-data file upload.

    Pipeline:
        1. Validate file (type, size, content)
        2. Extract text from the file
        3. Split text into chunks
        4. Generate embeddings for all chunks
        5. Store embeddings in FAISS vector store

    Returns JSON with processing summary or error details.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file field in request. Use key 'file'."}), 400

    file = request.files["file"]

    # Step 1 — Validate
    try:
        ext = validate_file(file)
    except FileValidationError as e:
        return jsonify({"error": str(e)}), 422

    filename = safe_filename(file.filename)
    file_bytes = file.read()

    # Step 2 — Extract text
    try:
        text = extract_text(file_bytes, ext)
    except ValueError as e:
        return jsonify({"error": str(e)}), 422

    # Step 3 — Chunk
    chunks = split_into_chunks(text)
    if not chunks:
        return jsonify({"error": "Could not produce any text chunks from the file."}), 422

    # Step 4 — Embed
    try:
        embeddings = embed_texts(chunks)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502

    # Step 5 — Store
    add_embeddings(embeddings, chunks, doc_name=filename)

    return jsonify({
        "message": f"'{filename}' processed successfully.",
        "filename": filename,
        "chunks_created": len(chunks),
        "characters_extracted": len(text),
    }), 200
>>>>>>> c5c01522fa4a6fcf8506b02f1a5a1a9bdbc5bc1f


@upload_bp.route("/documents", methods=["GET"])
def list_documents():
<<<<<<< HEAD
    names, total_chunks = vector_store.list_documents()
    return jsonify({"documents": names, "total_chunks": total_chunks})


@upload_bp.route("/documents/<name>", methods=["DELETE"])
def delete_document(name):
    removed = vector_store.delete_document(name)
    if removed == 0:
        return jsonify({"error": f"Document '{name}' not found."}), 404
    return jsonify({"message": f"Removed '{name}' ({removed} chunks deleted)."})


@upload_bp.route("/documents/<name>/chunks", methods=["GET"])
def get_chunks(name):
    chunks = vector_store.get_chunks_for_document(name)
    if not chunks:
        return jsonify({"error": f"No chunks found for '{name}'."}), 404
    return jsonify({
        "document": name,
        "total": len(chunks),
        "chunks": [{"index": i, "text": c} for i, c in enumerate(chunks)],
    })
=======
    """
    GET /api/documents
    Returns stats about all indexed documents in the vector store.
    """
    stats = get_store_stats()
    return jsonify(stats), 200


@upload_bp.route("/documents/<path:doc_name>/chunks", methods=["GET"])
def get_document_chunks(doc_name: str):
    """
    GET /api/documents/<doc_name>/chunks
    Returns all semantic chunks for a specific document.
    """
    if not doc_name:
        return jsonify({"error": "Document name is required."}), 400

    chunks = get_chunks_by_document(doc_name)
    if not chunks:
        return jsonify({"error": f"No chunks found for '{doc_name}'."}), 404

    return jsonify({"doc_name": doc_name, "total": len(chunks), "chunks": chunks}), 200


@upload_bp.route("/documents/<path:doc_name>", methods=["DELETE"])
def remove_document(doc_name: str):
    """
    DELETE /api/documents/<doc_name>
    Removes all chunks for the given document from the vector store.
    """
    if not doc_name:
        return jsonify({"error": "Document name is required."}), 400

    removed = delete_document(doc_name)
    if removed == 0:
        return jsonify({"error": f"Document '{doc_name}' not found."}), 404

    return jsonify({"message": f"Removed {removed} chunks for '{doc_name}'."}), 200
>>>>>>> c5c01522fa4a6fcf8506b02f1a5a1a9bdbc5bc1f
