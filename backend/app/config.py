import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Central configuration loaded from environment variables."""

    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_BASE_URL: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    CHAT_MODEL: str = os.getenv("CHAT_MODEL", "openai/gpt-4o-mini")

    MAX_FILE_SIZE_BYTES: int = int(os.getenv("MAX_FILE_SIZE_MB", 20)) * 1024 * 1024
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", 500))  # max word ceiling per semantic chunk
    TOP_K_RESULTS: int = int(os.getenv("TOP_K_RESULTS", 5))
    MAX_CHUNK_CHARS: int = int(os.getenv("MAX_CHUNK_CHARS", 600))  # truncate chunks before LLM prompt

    ALLOWED_EXTENSIONS: set = set(
        os.getenv("ALLOWED_EXTENSIONS", "pdf,docx,doc,csv,txt,xlsx,xls,pptx,json,md").split(",")
    )

    UPLOAD_FOLDER: str = os.path.join(os.path.dirname(__file__), "..", "uploads")
    VECTOR_STORE_PATH: str = os.path.join(os.path.dirname(__file__), "..", "vector_store")

    @classmethod
    def validate(cls):
        """Raise if critical config is missing."""
        if not cls.OPENROUTER_API_KEY:
            raise EnvironmentError("OPENROUTER_API_KEY is not set in .env")


config = Config()
