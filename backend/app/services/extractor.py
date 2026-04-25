import chardet
import PyPDF2
import pandas as pd
from docx import Document
from pptx import Presentation
import json
import io


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()

    if ext == "pdf":
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if ext in ("docx", "doc"):
        doc = Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in doc.paragraphs)

    if ext in ("xlsx", "xls"):
        df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None)
        return "\n".join(sheet.to_string(index=False) for sheet in df.values())

    if ext == "csv":
        encoding = chardet.detect(file_bytes)["encoding"] or "utf-8"
        df = pd.read_csv(io.BytesIO(file_bytes), encoding=encoding)
        return df.to_string(index=False)

    if ext == "pptx":
        prs = Presentation(io.BytesIO(file_bytes))
        texts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    texts.append(shape.text)
        return "\n".join(texts)

    if ext == "json":
        encoding = chardet.detect(file_bytes)["encoding"] or "utf-8"
        data = json.loads(file_bytes.decode(encoding))
        return json.dumps(data, indent=2)

    # txt, md and fallback
    encoding = chardet.detect(file_bytes)["encoding"] or "utf-8"
    return file_bytes.decode(encoding, errors="replace")
import io
import json
import chardet
import pandas as pd
import PyPDF2
from docx import Document
from pptx import Presentation


def extract_text(file_bytes: bytes, ext: str) -> str:
    """
    Dispatch text extraction based on file extension.

    Supported: pdf, docx, doc, txt, csv, xlsx, xls, pptx, json, md
    Returns extracted plain text string.
    Raises ValueError for unsupported types or extraction failures.
    """
    extractors = {
        "pdf":  _extract_pdf,
        "docx": _extract_docx,
        "doc":  _extract_docx,
        "txt":  _extract_text_plain,
        "md":   _extract_text_plain,
        "csv":  _extract_csv,
        "xlsx": _extract_excel,
        "xls":  _extract_excel,
        "pptx": _extract_pptx,
        "json": _extract_json,
    }

    handler = extractors.get(ext.lower())
    if not handler:
        raise ValueError(f"No extractor available for '.{ext}' files.")

    try:
        text = handler(file_bytes)
    except Exception as exc:
        raise ValueError(f"Failed to extract text from .{ext} file: {exc}") from exc

    text = text.strip()
    if not text:
        raise ValueError("No readable text found in the uploaded file.")

    return text


# ── Private extractors ────────────────────────────────────────────────────────

def _extract_pdf(data: bytes) -> str:
    reader = PyPDF2.PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def _extract_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _extract_text_plain(data: bytes) -> str:
    detected = chardet.detect(data)
    encoding = detected.get("encoding") or "utf-8"
    return data.decode(encoding, errors="replace")


def _extract_csv(data: bytes) -> str:
    detected = chardet.detect(data)
    encoding = detected.get("encoding") or "utf-8"
    df = pd.read_csv(io.BytesIO(data), encoding=encoding, dtype=str)
    return df.to_string(index=False)


def _extract_excel(data: bytes) -> str:
    sheets = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str)
    parts = []
    for sheet_name, df in sheets.items():
        parts.append(f"[Sheet: {sheet_name}]\n{df.to_string(index=False)}")
    return "\n\n".join(parts)


def _extract_pptx(data: bytes) -> str:
    prs = Presentation(io.BytesIO(data))
    lines = []
    for slide_num, slide in enumerate(prs.slides, 1):
        lines.append(f"[Slide {slide_num}]")
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        lines.append(text)
    return "\n".join(lines)


def _extract_json(data: bytes) -> str:
    detected = chardet.detect(data)
    encoding = detected.get("encoding") or "utf-8"
    obj = json.loads(data.decode(encoding, errors="replace"))
    return json.dumps(obj, indent=2, ensure_ascii=False)
