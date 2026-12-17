import os

import chromadb
from chromadb.config import Settings
from openai import OpenAI
from typing import Dict, List, Optional
from pathlib import Path

# One Settings object for every client in this process: Chroma refuses two
# PersistentClients on the same path with different settings.
CHROMA_SETTINGS = Settings(anonymized_telemetry=False)

DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
# Accepted "no filter" values coming from the UI / CLI
NO_FILTER_VALUES = {"", "all", "any", "none", "all missions"}
KNOWN_MISSIONS = ("apollo_11", "apollo_13", "challenger")
MAX_CHARS_PER_DOCUMENT = 1500


def discover_chroma_backends() -> Dict[str, Dict[str, str]]:
    """Discover available ChromaDB backends in the project directory"""
    backends = {}
    current_dir = Path(".")

    # Look for ChromaDB directories: any directory whose name starts with "chroma"
    # (e.g. chroma_db, chroma_db_openai) or that holds a chroma.sqlite3 file.
    chroma_dirs = sorted(
        d for d in current_dir.iterdir()
        if d.is_dir() and (d.name.lower().startswith("chroma") or (d / "chroma.sqlite3").exists())
    )

    for chroma_dir in chroma_dirs:
        try:
            client = chromadb.PersistentClient(path=str(chroma_dir), settings=CHROMA_SETTINGS)
            collections = client.list_collections()

            for collection in collections:
                key = f"{chroma_dir.name}::{collection.name}"
                try:
                    count = collection.count()
                except Exception:
                    count = "unknown"
                backends[key] = {
                    "directory": str(chroma_dir),
                    "collection_name": collection.name,
                    "display_name": f"{collection.name} ({chroma_dir.name}, {count} chunks)",
                    "document_count": count,
                }

        except Exception as e:
            # Keep inaccessible directories visible, with the error in the label
            error = str(e)
            backends[f"{chroma_dir.name}::error"] = {
                "directory": str(chroma_dir),
                "collection_name": "",
                "display_name": f"{chroma_dir.name} (error: {error[:50]}{'...' if len(error) > 50 else ''})",
                "document_count": 0,
            }

    return backends


def initialize_rag_system(chroma_dir: str, collection_name: str):
    """Initialize the RAG system with specified backend (cached for performance)

    Returns a tuple (collection, success, error) as expected by chat.py.
    """
    try:
        client = chromadb.PersistentClient(path=chroma_dir, settings=CHROMA_SETTINGS)
        collection = client.get_collection(name=collection_name)
        return collection, True, None
    except Exception as e:
        return None, False, str(e)


def _openai_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("CHROMA_OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_BASE_URL") or None)


def embed_query(query: str, model: str = DEFAULT_EMBEDDING_MODEL) -> List[float]:
    """Embed the user question with the same OpenAI model used by the pipeline"""
    response = _openai_client().embeddings.create(model=model, input=[query])
    return response.data[0].embedding


def build_where_filter(mission_filter: Optional[str]) -> Optional[Dict]:
    """Translate a mission choice into a ChromaDB metadata filter (None = all missions)"""
    if mission_filter is None or str(mission_filter).strip().lower() in NO_FILTER_VALUES:
        return None
    mission = str(mission_filter).strip().lower().replace(" ", "_")
    # Accept "Apollo 11", "apollo11", "apollo_11"
    mission = {"apollo11": "apollo_11", "apollo13": "apollo_13"}.get(mission, mission)
    return {"mission": mission}


def dedupe_and_sort(results: Dict, n_results: int) -> Dict:
    """Sort hits by distance (best first), drop repeated snippets, keep top n.

    Input and output use the ChromaDB query shape (lists of lists, one per query).
    """
    if not results or not results.get("documents") or not results["documents"][0]:
        return results
    documents = results["documents"][0]
    metadatas = (results.get("metadatas") or [[{}] * len(documents)])[0]
    distances = (results.get("distances") or [[0.0] * len(documents)])[0]
    ids = (results.get("ids") or [[str(i) for i in range(len(documents))]])[0]

    rows = sorted(zip(distances, ids, documents, metadatas), key=lambda r: r[0])
    seen, kept = set(), []
    for distance, doc_id, doc, meta in rows:
        fingerprint = " ".join(doc.split()).lower()
        if doc_id in seen or fingerprint in seen:
            continue
        seen.update({doc_id, fingerprint})
        kept.append((distance, doc_id, doc, meta))
        if len(kept) >= n_results:
            break

    return {
        "ids": [[r[1] for r in kept]],
        "documents": [[r[2] for r in kept]],
        "metadatas": [[r[3] for r in kept]],
        "distances": [[r[0] for r in kept]],
    }


def retrieve_documents(collection, query: str, n_results: int = 3,
                      mission_filter: Optional[str] = None) -> Optional[Dict]:
    """Retrieve relevant documents from ChromaDB with optional filtering"""
    if not query or not query.strip():
        return None
    n_results = max(1, int(n_results))

    # No filter for None / "all"; otherwise restrict to the chosen mission via metadata
    where = build_where_filter(mission_filter)

    # Embed the question with the collection's embedding model and run a similarity query.
    # Over-fetch so that duplicates can be removed and still leave n_results hits.
    model = (collection.metadata or {}).get("embedding_model", DEFAULT_EMBEDDING_MODEL)
    query_embedding = embed_query(query, model)
    available = collection.count()
    if available == 0:
        return None
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(available, n_results * 2),
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    return dedupe_and_sort(results, n_results)


def format_context(documents: List[str], metadatas: List[Dict]) -> str:
    """Format retrieved documents into context"""
    if not documents:
        return ""

    metadatas = metadatas or [{}] * len(documents)
    context_parts = ["=== Retrieved NASA mission documents ==="]
    seen = set()

    for doc, meta in zip(documents, metadatas):
        meta = meta or {}
        fingerprint = " ".join(doc.split()).lower()
        if fingerprint in seen:  # never pass the same snippet twice
            continue
        seen.add(fingerprint)
        i = len(seen)

        mission = str(meta.get("mission", "unknown")).replace("_", " ").title()
        source = meta.get("source", "unknown source")
        category = str(meta.get("document_category", "general")).replace("_", " ").title()
        chunk = meta.get("chunk_index")
        chunk_label = f", chunk {chunk}" if chunk is not None else ""

        context_parts.append(f"\n--- [Source {i}] {mission} | {source}{chunk_label} | {category} ---")

        text = doc.strip()
        if len(text) > MAX_CHARS_PER_DOCUMENT:
            text = text[:MAX_CHARS_PER_DOCUMENT].rstrip() + " ..."
        context_parts.append(text)

    context_parts.append("\n=== End of retrieved documents ===")
    return "\n".join(context_parts)
