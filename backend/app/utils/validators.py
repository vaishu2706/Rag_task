import os
from werkzeug.datastructures import FileStorage
from app.config import config


class FileValidationError(Exception):
    """Raised when an uploaded file fails validation."""
    pass


def validate_file(file: FileStorage) -> str:
    """
    Validate an uploaded file for:
    - Presence and non-empty filename
    - Allowed extension
    - File size within limit

    Returns the file extension (lowercase, no dot) on success.
    Raises FileValidationError with a descriptive message on failure.
    """
    if not file or not file.filename:
        raise FileValidationError("No file provided.")

    filename = file.filename.strip()
    if "." not in filename:
        raise FileValidationError("File has no extension.")

    ext = filename.rsplit(".", 1)[-1].lower()

    if ext not in config.ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(config.ALLOWED_EXTENSIONS))
        raise FileValidationError(
            f"File type '.{ext}' is not supported. Allowed types: {allowed}."
        )

    # Read size without saving — seek back after
    file.stream.seek(0, os.SEEK_END)
    size = file.stream.tell()
    file.stream.seek(0)

    max_mb = config.MAX_FILE_SIZE_BYTES // (1024 * 1024)
    if size > config.MAX_FILE_SIZE_BYTES:
        raise FileValidationError(
            f"File size {size / (1024*1024):.1f} MB exceeds the {max_mb} MB limit."
        )

    if size == 0:
        raise FileValidationError("Uploaded file is empty.")

    return ext


def safe_filename(filename: str) -> str:
    """
    Sanitize filename: keep only alphanumerics, dots, dashes, underscores.
    Prevents path traversal attacks.
    """
    import re
    name, _, ext = filename.rpartition(".")
    name = re.sub(r"[^\w\-]", "_", name)
    ext = re.sub(r"[^\w]", "", ext)
    return f"{name}.{ext}" if ext else name
