import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent

# files that belong to the project
SCHEMA_PATH = ROOT / "data" / "schema.sql"
QUOTES_CSV = ROOT / "data" / "quotes.csv"
POLICY_TXT = ROOT / "policies" / "procurement_policy.txt"

# files the app creates; the whole folder can be deleted and rebuilt
STORAGE = ROOT / "storage"
DB_PATH = STORAGE / "procure.db"
CHECKPOINT_PATH = STORAGE / "checkpoints.db"
POLICY_PDF = STORAGE / "procurement_policy.pdf"
QUOTES_DIR = STORAGE / "quotes"
ORDERS_DIR = STORAGE / "orders"
CHROMA_DIR = STORAGE / "chroma"
MODEL_CACHE = STORAGE / "models"

LLM_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

MAX_REVISIONS = 2
