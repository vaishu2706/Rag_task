from app.config import config


def validate_file(filename: str, file_bytes: bytes) -> str | None:
    """Return error string or None if valid."""
    if "." not in filename:
        return "File has no extension."
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        return f"'.{ext}' is not a supported file type."
    if len(file_bytes) == 0:
        return "File is empty."
    if len(file_bytes) > config.MAX_FILE_SIZE_BYTES:
        return f"File exceeds {config.MAX_FILE_SIZE_BYTES // (1024*1024)} MB limit."
    return None


def validate_query(query: str, top_k) -> str | None:
    """Return error string or None if valid."""
    if not isinstance(query, str) or not query.strip():
        return "Query must be a non-empty string."
    if len(query) > 2000:
        return "Query exceeds 2000 character limit."
    if not isinstance(top_k, int) or not (1 <= top_k <= 20):
        return "top_k must be an integer between 1 and 20."
    return None
