from flask import Blueprint, request, jsonify
from app.services.extractor import extract_text
from app.services.chunker import chunk_text
from app.services.embedder import embed_texts
from app.services import vector_store
from app.utils.validators import validate_file

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/upload", methods=["POST"])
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


@upload_bp.route("/documents", methods=["GET"])
def list_documents():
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
