"""Prepares everything the app needs. Safe to run again: finished parts are skipped.

    uv run python -m scripts.setup
    uv run python -m scripts.setup --reset     delete all generated files and start over
"""
import hashlib
import shutil
import sys

import config
from rag.store import build_store
from scripts.make_data import make_data
from scripts.make_pdfs import make_policy, make_quotes
from services.database import upgrade

# remembers which version of the policy was indexed
INDEXED_POLICY = config.STORAGE / "indexed_policy.txt"


def main():
    if "--reset" in sys.argv:
        # the downloaded model is kept, it never changes
        for path in config.STORAGE.glob("*"):
            if path != config.MODEL_CACHE:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
    config.STORAGE.mkdir(exist_ok=True)

    if config.DB_PATH.exists():
        upgrade()
        print("database: already there")
    else:
        for table, count in make_data().items():
            print(f"{table}: {count}")

    print("policy pages:", make_policy())
    print("quote files:", make_quotes())

    version = hashlib.sha256(config.POLICY_TXT.read_bytes()).hexdigest()
    if INDEXED_POLICY.exists() and INDEXED_POLICY.read_text() == version:
        print("policy index: already there")
    else:
        print("building the policy index (the first run downloads the model)...")
        print("rules indexed:", build_store())
        INDEXED_POLICY.write_text(version)
    print("\nReady.")


if __name__ == "__main__":
    main()
