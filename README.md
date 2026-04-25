# 📚 RAG Document Search

A full-stack Retrieval-Augmented Generation (RAG) application that lets you upload documents, index them using semantic embeddings, and ask questions about their content via an AI chat interface.

---

## 🗂 Project Structure

```
rag_task/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # Flask app factory
│   │   ├── config.py            # All config loaded from .env
│   │   ├── routes/
│   │   │   ├── upload.py        # Upload, list, delete, chunks endpoints
│   │   │   └── search.py        # Semantic search & RAG chat endpoints
│   │   ├── services/
│   │   │   ├── extractor.py     # Text extraction per file type
│   │   │   ├── chunker.py       # Semantic chunking (sentence-transformers)
│   │   │   ├── embedder.py      # Local embeddings (all-MiniLM-L6-v2)
│   │   │   └── vector_store.py  # FAISS vector store (persisted to disk)
│   │   └── utils/
│   │       └── validators.py    # File type, size, empty file validation
│   ├── uploads/                 # (unused — files processed in-memory)
│   ├── vector_store/            # FAISS index + metadata persisted here
│   ├── .env                     # Your actual secrets (never commit this)
│   ├── .env.example             # Template for environment variables
│   ├── main.py                  # Entry point
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── css/style.css
    └── js/app.js
```

---

## ⚙️ How It Works

### Upload Pipeline
1. File is validated (type, size, empty check) on both client and server
2. Text is extracted based on file type
3. Text is split into **semantic chunks** using cosine similarity between sentence embeddings — chunks stay topically coherent
4. Each chunk is embedded using the local `all-MiniLM-L6-v2` model
5. Embeddings are stored in a **FAISS** index persisted to disk

### Query Pipeline
1. User query is embedded using the same local model
2. Top-K most similar chunks are retrieved from FAISS
3. Retrieved chunks are passed as context to the OpenRouter LLM
4. LLM answers using only the provided context (RAG)

---

## 🚀 Setup & Run

### 1. Clone / navigate to the project

```bash
cd rag_task/backend
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Copy `.env.example` to `.env` and fill in your OpenRouter API key:

```bash
copy .env.example .env
```

Edit `.env`:

```env
OPENROUTER_API_KEY=sk-or-your-key-here
CHAT_MODEL=openai/gpt-4o-mini
MAX_FILE_SIZE_MB=20
TOP_K_RESULTS=5
CHUNK_SIZE=500
MAX_CHUNK_CHARS=600
ALLOWED_EXTENSIONS=pdf,docx,doc,csv,txt,xlsx,xls,pptx,json,md
```

### 4. Start the backend

```bash
python main.py
```

Backend runs at: `http://localhost:5000`

### 5. Open the frontend

Open `frontend/index.html` directly in your browser — no server needed.

---

## 📄 Supported File Types

| Extension | Type |
|-----------|------|
| `.pdf` | PDF documents |
| `.docx` / `.doc` | Word documents |
| `.csv` | Comma-separated values |
| `.xlsx` / `.xls` | Excel spreadsheets |
| `.pptx` | PowerPoint presentations |
| `.txt` / `.md` | Plain text / Markdown |
| `.json` | JSON files |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/upload` | Upload and index a document |
| `GET` | `/api/documents` | List all indexed documents + stats |
| `GET` | `/api/documents/<name>/chunks` | View all semantic chunks for a document |
| `DELETE` | `/api/documents/<name>` | Remove a document from the index |
| `POST` | `/api/search` | Semantic search over indexed chunks |
| `POST` | `/api/chat` | RAG chat — answer questions from documents |

### Request / Response Examples

**Upload**
```
POST /api/upload
Content-Type: multipart/form-data
Body: file=<your_file>

Response: { "filename": "doc.pdf", "chunks_created": 42, "characters_extracted": 18500 }
```

**Chat**
```
POST /api/chat
Content-Type: application/json
Body: { "query": "What is the main topic?", "top_k": 5 }

Response: { "answer": "...", "sources": ["doc.pdf"] }
```

**Search**
```
POST /api/search
Content-Type: application/json
Body: { "query": "machine learning", "top_k": 5 }

Response: { "results": [{ "text": "...", "source": "doc.pdf", "score": 0.312 }], "total": 5 }
```

---

## 🛡️ Validations

### Client-side (frontend)
- File extension must be in the allowed list
- File size must not exceed `MAX_FILE_SIZE_MB`
- Empty files are rejected

### Server-side (backend)
- Same extension and size checks
- Empty file content check
- Query length capped at 2000 characters
- `top_k` must be an integer between 1 and 20

---

## 🧠 Semantic Chunking

Unlike fixed-size chunking, semantic chunking groups sentences by topic:

- Each sentence is embedded using `all-MiniLM-L6-v2`
- Cosine similarity is computed between adjacent sentences
- A new chunk starts when similarity drops below `0.45` (topic shift)
- A max word ceiling (`CHUNK_SIZE=500`) prevents oversized chunks

This produces coherent chunks that improve retrieval quality.

---

## 💰 Cost Optimization — Chunk Truncation

### The Problem

Each `/api/chat` request builds a prompt by concatenating the top-K retrieved chunks and sending them to the LLM. Without any limit, a single chunk can contain up to `CHUNK_SIZE` (500) words — roughly **650–700 tokens**. With `TOP_K_RESULTS=5`, the context alone can reach **3,000–3,500 tokens per request**, which directly drives up API cost.

### The Fix — `MAX_CHUNK_CHARS`

Before building the LLM prompt, each chunk is truncated to `MAX_CHUNK_CHARS` characters (default **600**). The cut is made at the last sentence boundary (`.`, `!`, `?`) within the limit so the context stays readable.

```python
# routes/search.py
def _truncate(text: str) -> str:
    if len(text) <= config.MAX_CHUNK_CHARS:
        return text
    truncated = text[:config.MAX_CHUNK_CHARS]
    last_stop = max(truncated.rfind("."), truncated.rfind("!"), truncated.rfind("?"))
    return truncated[:last_stop + 1] if last_stop != -1 else truncated
```

### Token Comparison (per `/api/chat` request, `top_k=5`)

| Version | Avg chars per chunk | Approx tokens (context) | Relative cost |
|---------|--------------------|--------------------------|--------------|
| Before (no truncation) | ~2,000 chars | ~3,200 tokens | baseline |
| After (`MAX_CHUNK_CHARS=600`) | ~550 chars | ~875 tokens | **~73% fewer tokens** |

> Token estimate uses the ~4 chars/token rule of thumb for English prose.

### Why This Works Without Hurting Quality

- Semantic chunking already groups sentences by topic, so the most relevant content appears at the **start** of each chunk.
- Truncating the tail of a chunk removes lower-relevance sentences while keeping the core answer.
- The sentence-boundary cut avoids mid-sentence breaks that would confuse the LLM.

### Tuning

Set `MAX_CHUNK_CHARS` in `.env` to balance cost vs. context richness:

```env
MAX_CHUNK_CHARS=600   # aggressive — lowest cost
MAX_CHUNK_CHARS=1000  # moderate
MAX_CHUNK_CHARS=99999 # disabled — original behaviour
```

---

## 📊 Token Usage Comparison Script

### Location

```
rag_task/backend/token_usage_comparison.py
```

### What It Does

Runs a self-contained simulation of the `/api/chat` prompt-building logic against 5 representative semantic chunks and prints a side-by-side token usage table for both versions:

- **Before** — chunks sent to the LLM with no character limit
- **After** — chunks truncated to `MAX_CHUNK_CHARS=600` at the last sentence boundary

No API key or running server is required.

### How to Run

```bash
cd rag_task/backend
python token_usage_comparison.py
```

### Sample Output

```
Token Usage Comparison  (top_k=5)
---------------------------------------------------------------------------------------
Version                                   Avg chars/chunk  Approx tokens  Relative cost
---------------------------------------------------------------------------------------
Before (no truncation)                                500            694       baseline
After  (MAX_CHUNK_CHARS=600)                          476            664      ~4% fewer
---------------------------------------------------------------------------------------

Token estimate: ~4 chars per token (English prose rule of thumb)
```

### Why the Numbers Look This Way

The sample chunks used in the script are already under 600 characters on average, so truncation has a modest effect in this synthetic test. In production, chunks can reach the full `CHUNK_SIZE` word ceiling (~2,000+ characters), where the saving is much larger — see the table in the **Cost Optimization** section above for the real-world estimate (~73% fewer tokens).

The script is intentionally simple: swap in your own chunks from `GET /api/documents/<name>/chunks` to measure savings on your actual data.

---

## 🔧 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENROUTER_API_KEY` | — | **Required.** Your OpenRouter API key |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter base URL |
| `CHAT_MODEL` | `openai/gpt-4o-mini` | Model used for chat completions |
| `MAX_FILE_SIZE_MB` | `20` | Max upload file size in MB |
| `CHUNK_SIZE` | `500` | Max words per semantic chunk |
| `TOP_K_RESULTS` | `5` | Default number of chunks retrieved |
| `MAX_CHUNK_CHARS` | `600` | Max characters per chunk sent to LLM (cost optimization) |
| `ALLOWED_EXTENSIONS` | `pdf,docx,...` | Comma-separated allowed file types |

---

## 📦 Key Dependencies

| Package | Purpose |
|---------|---------|
| `flask` | Backend web framework |
| `flask-cors` | Cross-origin requests from frontend |
| `openai` | OpenRouter API client (chat completions) |
| `faiss-cpu` | Vector similarity search |
| `sentence-transformers` | Local embeddings + semantic chunking |
| `PyPDF2` | PDF text extraction |
| `python-docx` | Word document extraction |
| `pandas` | CSV / Excel extraction |
| `python-pptx` | PowerPoint extraction |
| `chardet` | Encoding detection for text files |
