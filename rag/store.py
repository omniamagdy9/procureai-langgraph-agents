from functools import lru_cache

from fastembed import TextEmbedding
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

import config
from rag.chunks import load_chunks


class LocalEmbeddings(Embeddings):
    """Multilingual model that runs on the CPU, no API key needed."""

    def __init__(self):
        self.model = TextEmbedding(config.EMBEDDING_MODEL, cache_dir=str(config.MODEL_CACHE))

    def embed_documents(self, texts):
        return [vector.tolist() for vector in self.model.embed(texts)]

    def embed_query(self, text):
        return self.embed_documents([text])[0]


@lru_cache
def get_store():
    return Chroma(
        collection_name="policies",
        embedding_function=LocalEmbeddings(),
        persist_directory=str(config.CHROMA_DIR),
    )


def build_store():
    store = get_store()
    # start clean, so rules deleted from the policy do not stay behind
    store.reset_collection()

    chunks = load_chunks()
    store.add_texts(
        texts=[c["text"] for c in chunks],
        metadatas=[{"rule": c["rule"], "page": c["page"]} for c in chunks],
        ids=[c["rule"] for c in chunks],
    )
    return len(chunks)
