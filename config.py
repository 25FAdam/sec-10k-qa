import os
from dotenv import load_dotenv

load_dotenv()

# Folders
PDF_FOLDER = "data/pdfs"
INDEX_FOLDER = "index"

# Chunking (sizes are in words)
CHUNK_SIZE_WORDS = 400
CHUNK_OVERLAP_WORDS = 50

# Search
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
TOP_K = 6

# LLM (read from .env)
LLM_BASE_URL = os.getenv("LLM_BASE_URL")
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL")
