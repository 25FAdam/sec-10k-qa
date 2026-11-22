import os
from dotenv import load_dotenv

load_dotenv()

# Folders
PDF_FOLDER = "data/pdfs"
PAGES_FOLDER = "data/pages"
INDEX_FOLDER = "index"

# PDF parsing
PARSE_WORKERS = 6

COMPANY_NAMES = {"tesla": "Tesla", "gm": "General Motors", "ford": "Ford"}
YEARS = [2022, 2023, 2024, 2025]

# Chunking (in tokens, bge reads max 512)
CHUNK_SIZE_TOKENS = 500
CHUNK_OVERLAP_TOKENS = 50

# Search
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
COLLECTION_NAME = "chunks"
TOP_K = 6
SEARCH_CANDIDATES = 20

# LLM (read from .env)
LLM_BASE_URL = os.getenv("LLM_BASE_URL")
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL")

# Evaluation
EVAL_FILE = "eval/questions.json"
EVAL_PAUSE_SECONDS = 20
