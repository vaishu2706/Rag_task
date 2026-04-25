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
