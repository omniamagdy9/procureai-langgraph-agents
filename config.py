import os
import sqlite3
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Chroma needs SQLite 3.35 or newer, and some Linux servers have an older one
if sqlite3.sqlite_version_info < (3, 35, 0):
    import pysqlite3

    sys.modules["sqlite3"] = pysqlite3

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
MAX_DRAFTS = 2  # the first report and one correction

# budgets where the policy starts asking for one more quote (rules 3.1 to 3.3)
QUOTE_LIMITS = (50_000, 500_000)
SPLIT_DAYS = 30
