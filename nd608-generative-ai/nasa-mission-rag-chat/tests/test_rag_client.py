import chromadb
import pytest

import rag_client
from conftest import fake_embed

DOCS = [
    ("a11_1", "The Eagle has landed at Tranquility Base.", "apollo_11"),
    ("a11_2", "The Eagle has landed at Tranquility Base.", "apollo_11"),  # duplicate text
    ("a11_3", "Program alarm 1202 during powered descent.", "apollo_11"),
    ("a13_1", "Houston, we've had a problem. Main B bus undervolt.", "apollo_13"),
    ("a13_2", "Oxygen tank 2 pressure dropped and fuel cells failed.", "apollo_13"),
    ("ch_1", "Obviously a major malfunction. We have no downlink.", "challenger"),
]


@pytest.fixture
def collection(tmp_path, monkeypatch):
    monkeypatch.setattr(rag_client, "embed_query", lambda q, model=None: fake_embed(q))
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma_db_x"), settings=rag_client.CHROMA_SETTINGS)
    col = client.get_or_create_collection(
        "nasa_test", embedding_function=None,
        metadata={"hnsw:space": "cosine", "embedding_model": "text-embedding-3-small"})
    col.add(
        ids=[d[0] for d in DOCS],
        documents=[d[1] for d in DOCS],
        metadatas=[{"mission": d[2], "source": f"src_{d[0]}", "chunk_index": i,
                    "document_category": "technical"} for i, d in enumerate(DOCS)],
        embeddings=[fake_embed(d[1]) for d in DOCS],
    )
    return col


@pytest.mark.parametrize("value,expected", [
    (None, None), ("all", None), ("All", None), ("", None),
    ("apollo_13", {"mission": "apollo_13"}), ("Apollo 11", {"mission": "apollo_11"}),
    ("apollo13", {"mission": "apollo_13"}), ("challenger", {"mission": "challenger"}),
])
def test_where_filter(value, expected):
    assert rag_client.build_where_filter(value) == expected


def test_retrieve_topk_sorted_and_deduped(collection):
    res = rag_client.retrieve_documents(collection, "Eagle has landed Tranquility", n_results=3)
    docs, dists = res["documents"][0], res["distances"][0]
    assert len(docs) == 3
    assert dists == sorted(dists)
    assert len({" ".join(d.split()) for d in docs}) == len(docs)  # no repeated snippet
    assert docs[0].startswith("The Eagle has landed")


@pytest.mark.parametrize("k", [1, 2, 5])
def test_k_is_configurable(collection, k):
    res = rag_client.retrieve_documents(collection, "mission", n_results=k)
    assert len(res["documents"][0]) == k


def test_mission_filter_restricts_results(collection):
    res = rag_client.retrieve_documents(collection, "Eagle has landed", n_results=5, mission_filter="apollo_13")
    assert res["metadatas"][0]
    assert all(m["mission"] == "apollo_13" for m in res["metadatas"][0])


def test_empty_query_returns_none(collection):
    assert rag_client.retrieve_documents(collection, "  ", 3) is None


def test_format_context_separators_sources_dedupe_truncation():
    long_doc = "x" * (rag_client.MAX_CHARS_PER_DOCUMENT + 500)
    ctx = rag_client.format_context(
        ["Doc one.", "Doc  one.", long_doc],
        [{"mission": "apollo_11", "source": "a11_tec", "chunk_index": 4, "document_category": "technical"},
         {"mission": "apollo_11", "source": "a11_tec", "chunk_index": 5},
         {"mission": "challenger", "source": "108-AAG"}],
    )
    assert "--- [Source 1] Apollo 11 | a11_tec, chunk 4 | Technical ---" in ctx
    assert "[Source 2] Challenger | 108-AAG" in ctx
    assert ctx.count("Doc one.") == 1  # duplicate (whitespace-insensitive) dropped
    assert "[Source 3]" not in ctx
    assert "x" * (rag_client.MAX_CHARS_PER_DOCUMENT + 1) not in ctx
    assert rag_client.format_context([], []) == ""


def test_initialize_and_discover(collection, tmp_path, monkeypatch):
    col, ok, err = rag_client.initialize_rag_system(str(tmp_path / "chroma_db_x"), "nasa_test")
    assert ok and err is None and col.count() == len(DOCS)
    col, ok, err = rag_client.initialize_rag_system(str(tmp_path / "chroma_db_x"), "missing")
    assert not ok and col is None and err
    monkeypatch.chdir(tmp_path)
    backends = rag_client.discover_chroma_backends()
    assert "chroma_db_x::nasa_test" in backends
    b = backends["chroma_db_x::nasa_test"]
    assert b["collection_name"] == "nasa_test" and b["document_count"] == len(DOCS)
