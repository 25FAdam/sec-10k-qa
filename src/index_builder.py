import time

import chromadb
from sentence_transformers import SentenceTransformer

import config
from src.chunking import split_into_chunks
from src.pdf_loader import load_all_pages


def build_index():
    chunks = split_into_chunks(load_all_pages())
    print(f"{len(chunks)} chunks")

    start = time.time()
    model = SentenceTransformer(config.EMBEDDING_MODEL)
    embeddings = model.encode(
        [chunk["text"] for chunk in chunks],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    print(f"embedded in {time.time() - start:.0f}s")

    client = chromadb.PersistentClient(path=config.INDEX_FOLDER)
    # always build from scratch
    if config.COLLECTION_NAME in [c.name for c in client.list_collections()]:
        client.delete_collection(config.COLLECTION_NAME)
    collection = client.create_collection(
        config.COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )

    ids = [f"{c['company']}_{c['year']}_p{c['page_number']}_{i}" for i, c in enumerate(chunks)]
    metadatas = [
        {"company": c["company"], "year": c["year"], "page_number": c["page_number"]}
        for c in chunks
    ]

    # chroma has a max batch size
    step = 1000
    for i in range(0, len(chunks), step):
        collection.add(
            ids=ids[i:i + step],
            embeddings=embeddings[i:i + step].tolist(),
            documents=[c["text"] for c in chunks[i:i + step]],
            metadatas=metadatas[i:i + step],
        )
    print(f"saved {collection.count()} chunks to {config.INDEX_FOLDER}/")


if __name__ == "__main__":
    build_index()
