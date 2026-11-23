import re
import sys
from functools import lru_cache

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

import config

# bge wants this in front of the question, not in front of the chunks
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

model = SentenceTransformer(config.EMBEDDING_MODEL)
collection = chromadb.PersistentClient(path=config.INDEX_FOLDER).get_collection(config.COLLECTION_NAME)

# bm25 needs all texts in memory
stored = collection.get(include=["documents", "metadatas"])
all_chunks = [
    {**meta, "id": id, "text": text}
    for id, text, meta in zip(stored["ids"], stored["documents"], stored["metadatas"])
]
chunks_by_id = {c["id"]: c for c in all_chunks}


def split_words(text):
    # cut plural s, so "revenue" also matches "Total revenues"
    words = re.findall(r"\w+", text.lower())
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


def make_filter(company, year):
    parts = []
    if company:
        parts.append({"company": company})
    if year:
        parts.append({"year": year})
    if len(parts) == 2:
        return {"$and": parts}
    return parts[0] if parts else None


def vector_search(question, company, year, n):
    embedding = model.encode([QUERY_PREFIX + question], normalize_embeddings=True).tolist()
    result = collection.query(query_embeddings=embedding, n_results=n, where=make_filter(company, year))
    return result["ids"][0]


@lru_cache
def get_bm25(company, year):
    # building it takes a while, so only once per company/year
    chunks = [
        c for c in all_chunks
        if (not company or c["company"] == company) and (not year or c["year"] == year)
    ]
    return chunks, BM25Okapi([split_words(c["text"]) for c in chunks])


def keyword_search(question, company, year, n):
    chunks, bm25 = get_bm25(company, year)
    scores = bm25.get_scores(split_words(question))
    best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:n]
    return [chunks[i]["id"] for i in best]


def search_chunks(question, company=None, year=None, top_k=config.TOP_K):
    # rrf: only ranks count, cosine and bm25 scores aren't comparable
    n = config.SEARCH_CANDIDATES
    scores = {}
    for ids in (vector_search(question, company, year, n), keyword_search(question, company, year, n)):
        for rank, id in enumerate(ids):
            scores[id] = scores.get(id, 0) + 1 / (60 + rank)

    best = sorted(scores, key=scores.get, reverse=True)[:top_k]
    return [chunks_by_id[id] for id in best]


if __name__ == "__main__":
    # python -m src.retriever "question" [company] [year]
    question = sys.argv[1]
    company = sys.argv[2] if len(sys.argv) > 2 else None
    year = int(sys.argv[3]) if len(sys.argv) > 3 else None
    for chunk in search_chunks(question, company, year):
        print("=" * 60)
        print(chunk["text"][:500])
