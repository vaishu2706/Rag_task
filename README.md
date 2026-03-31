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

## 🔧 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENROUTER_API_KEY` | — | **Required.** Your OpenRouter API key |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter base URL |
| `CHAT_MODEL` | `openai/gpt-4o-mini` | Model used for chat completions |
| `MAX_FILE_SIZE_MB` | `20` | Max upload file size in MB |
| `CHUNK_SIZE` | `500` | Max words per semantic chunk |
| `TOP_K_RESULTS` | `5` | Default number of chunks retrieved |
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
