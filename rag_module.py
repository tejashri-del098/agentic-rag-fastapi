import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

# Paths
RAW_CATALOG = Path("shl_product_catalog_raw.json")
CLEAN_CATALOG = Path("shl_product_catalog.json")
DB_PATH = Path("./chroma_db")

# Embedding model – deterministic for reproducibility
EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")

# ------------------- Helper utilities -------------------

def _load_catalog(path: Path) -> List[Dict[str, Any]]:
    """Load a JSON catalog file as a list of dictionaries."""
    return json.loads(path.read_text(encoding="utf-8"))

def _chunk_item(item: Dict[str, Any], max_chars: int = 500) -> List[Dict[str, Any]]:
    """Break a catalog item into one or more text chunks.

    Each chunk carries the original item's ID so we can later reconstruct
    metadata (name, link, test_type, etc.). The `max_chars` limit keeps the
    embedding size reasonable for the MiniLM model.
    """
    # Concatenate the most useful fields into a single description
    parts = [
        f"Name: {item.get('name', '')}",
        f"Description: {item.get('description', '')}",
        f"Competencies: {', '.join(item.get('competencies', []))}",
        f"Seniorities: {', '.join(item.get('seniorities', []))}",
        f"Duration: {item.get('duration', '')}",
        f"Tags: {', '.join(item.get('tags', []))}",
    ]
    full_text = "\n".join([p for p in parts if p])

    # Simple chunking – split on newline boundaries, then combine until max_chars
    chunks: List[Dict[str, Any]] = []
    buffer = ""
    for line in full_text.split("\n"):
        if len(buffer) + len(line) + 1 <= max_chars:
            buffer += ("\n" if buffer else "") + line
        else:
            chunks.append({"id": item["entity_id"], "text": buffer})
            buffer = line
    if buffer:
        chunks.append({"id": item["entity_id"], "text": buffer})
    return chunks

def _embed_texts(texts: List[str]) -> List[List[float]]:
    """Return embeddings for a list of strings using the global EMBEDDER."""
    return EMBEDDER.encode(texts, normalize_embeddings=True).tolist()

# ------------------- RAG pipeline -------------------

def build_vector_store(clean_catalog_path: Path = CLEAN_CATALOG) -> chromadb.api.models.Collection:
    """Create (or load) a Chromadb collection populated with embeddings.

    The collection name is deterministic based on the catalog file hash –
    this prevents accidental duplication when the script is re‑run.
    """
    catalog = _load_catalog(clean_catalog_path)
    # Generate a reproducible collection name
    catalog_hash = hashlib.sha256(clean_catalog_path.read_bytes()).hexdigest()[:8]
    collection_name = f"shl_rag_{catalog_hash}"

    client = chromadb.PersistentClient(
        path=str(DB_PATH),
        settings=Settings(anonymized_telemetry=False)
    )
    # Re‑use existing collection if present
    if collection_name in client.list_collections():
        collection = client.get_collection(name=collection_name)
        print(f"✅ Loaded existing collection '{collection_name}'.")
        return collection

    collection = client.create_collection(name=collection_name)
    print(f"🔧 Created new collection '{collection_name}'. Populating…")

    # Prepare data for bulk upsert
    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, Any]] = []
    for item in catalog:
        chunks = _chunk_item(item)
        for idx, chunk in enumerate(chunks):
            # Unique ID per chunk – combine entity ID with chunk index
            uid = f"{item['entity_id']}_{idx}"
            ids.append(uid)
            documents.append(chunk["text"])
            # Store minimal metadata for later filtering / display
            meta = {
                "entity_id": item["entity_id"],
                "name": item.get("name") or "",
                "link": item.get("link") or "",
                "test_type": item.get("test_type") or "",
            }
            tags = item.get("tags")
            if tags:
                meta["tags"] = tags
            metadatas.append(meta)

    embeddings = _embed_texts(documents)
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    print(f"✅ Upserted {len(ids)} chunks into collection '{collection_name}'.")
    return collection

def query_collection(
    query: str,
    top_k: int = 5,
    filter_tags: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """Perform a semantic search against the RAG collection.

    Parameters
    ----------
    query: str – user query.
    top_k: int – number of nearest neighbours to return.
    filter_tags: optional list of tags to restrict results (e.g., "Java").
    """
    client = chromadb.PersistentClient(path=str(DB_PATH), settings=Settings(anonymized_telemetry=False))
    # Find the collection (there should be only one – we use the same hash logic)
    collections = client.list_collections()
    if not collections:
        raise RuntimeError("No Chromadb collection found – run build_vector_store() first.")
    # In newer chromadb, list_collections returns Collection objects; in older ones, strings.
    collection = collections[0] if hasattr(collections[0], "query") else client.get_collection(name=collections[0])

    query_emb = _embed_texts([query])[0]
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k,
        where={"tags": {"$in": filter_tags}} if filter_tags else None,
    )
    # The query returns parallel lists – we zip them into a nice dict list
    merged = []
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        merged.append({"text": doc, **meta})
    return merged

if __name__ == "__main__":
    # 1️⃣ Build the vector store (run once after catalog cleaning)
    coll = build_vector_store()
    # 2️⃣ Example query demo
    demo_q = "Python developer assessment focusing on data structures"
    hits = query_collection(demo_q, top_k=5)
    print("🔎 Top results for demo query:")
    for i, hit in enumerate(hits, 1):
        print(f"{i}. {hit['name']} – {hit['link']}")
        print(f"   snippet: {hit['text'][:200].replace('\n', ' ')}…\n")
