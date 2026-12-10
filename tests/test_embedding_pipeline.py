import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROOT, fake_embed
from embedding_pipeline import ChromaEmbeddingPipelineTextOnly

TEXT = " ".join(
    f"Sentence number {i} talks about the lunar module and the command module. "
    for i in range(80)
) + "\nFinal line without a period"


def make_pipeline(tmp_path, chunk_size=300, chunk_overlap=60, name="test_collection"):
    p = ChromaEmbeddingPipelineTextOnly(
        openai_api_key=None,  # no client; embeddings are faked below
        chroma_persist_directory=str(tmp_path / "chroma_db_test"),
        collection_name=name,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    p.get_embeddings = lambda texts: [fake_embed(t) for t in texts]
    return p


def write_mission_file(base: Path, mission_dir: str, name: str, text: str) -> Path:
    d = base / "data_text" / mission_dir
    d.mkdir(parents=True, exist_ok=True)
    f = d / name
    f.write_text(text, encoding="utf-8")
    return f


@pytest.mark.parametrize("size,overlap", [(300, 60), (500, 100), (120, 0), (1000, 200)])
def test_chunks_never_exceed_size_and_overlap_is_consistent(tmp_path, size, overlap):
    p = make_pipeline(tmp_path, size, overlap)
    chunks = p.chunk_text(TEXT, {"source": "s"})
    assert len(chunks) > 1
    for text, meta in chunks:
        assert len(text) <= size
        assert meta["chunk_length"] == len(text)
    starts = [m["chunk_start"] for _, m in chunks]
    ends = [m["chunk_end"] for _, m in chunks]
    stripped = TEXT.strip()
    assert starts[0] == 0 and ends[-1] == len(stripped)  # whole text covered
    for i in range(len(chunks) - 1):
        # next chunk starts exactly `overlap` characters before the previous one ends
        assert starts[i + 1] == ends[i] - overlap
        if overlap:
            assert chunks[i][0][-overlap:] == chunks[i + 1][0][:overlap]


def test_chunks_prefer_sentence_boundaries(tmp_path):
    p = make_pipeline(tmp_path, 300, 60)
    chunks = p.chunk_text(TEXT, {})
    assert all(t.rstrip().endswith(".") for t, _ in chunks[:-1])


def test_short_text_is_single_chunk(tmp_path):
    p = make_pipeline(tmp_path, 500, 100)
    chunks = p.chunk_text("Houston, we've had a problem.", {"mission": "apollo_13"})
    assert len(chunks) == 1
    assert chunks[0][1]["total_chunks"] == 1 and chunks[0][1]["mission"] == "apollo_13"
    assert p.chunk_text("   ", {}) == []


def test_invalid_chunk_settings_rejected(tmp_path):
    with pytest.raises(ValueError):
        make_pipeline(tmp_path, 100, 100)
    with pytest.raises(ValueError):
        make_pipeline(tmp_path, 0, 0)


def test_metadata_has_source_path_and_mission(tmp_path):
    p = make_pipeline(tmp_path)
    f = write_mission_file(tmp_path, "apollo13", "AS13_PAO_textract_full_text.txt", TEXT)
    docs = p.process_text_file(f)
    assert docs
    for _, meta in docs:
        assert meta["mission"] == "apollo_13"
        assert meta["source"] == "AS13_PAO_textract_full_text"
        assert meta["file_path"] == str(f)
        assert meta["document_category"] == "public_affairs_officer"
    doc_id = p.generate_document_id(f, docs[3][1])
    assert doc_id == "apollo_13_AS13_PAO_textract_full_text_chunk_0003"


def test_update_modes_skip_update_replace(tmp_path):
    p = make_pipeline(tmp_path)
    f = write_mission_file(tmp_path, "challenger", "107-AAG_STS-51L_Mission_Audio_transcript.txt", TEXT)
    docs = p.process_text_file(f)
    n = len(docs)

    first = p.add_documents_to_collection(docs, f, batch_size=7, update_mode="skip")
    assert first == {"added": n, "updated": 0, "skipped": 0}
    assert p.collection.count() == n

    again = p.add_documents_to_collection(docs, f, batch_size=7, update_mode="skip")
    assert again == {"added": 0, "updated": 0, "skipped": n}

    updated = p.add_documents_to_collection(docs, f, batch_size=7, update_mode="update")
    assert updated == {"added": 0, "updated": n, "skipped": 0}
    assert p.collection.count() == n

    # replace removes stale chunks: re-chunk a shorter version of the file
    f.write_text(TEXT[:700], encoding="utf-8")
    short_docs = p.process_text_file(f)
    replaced = p.add_documents_to_collection(short_docs, f, update_mode="replace")
    assert replaced["added"] == len(short_docs)
    assert p.collection.count() == len(short_docs) < n


def test_process_all_and_stats(tmp_path):
    p = make_pipeline(tmp_path)
    write_mission_file(tmp_path, "apollo11", "a11transcript_tec_textract_full_text.txt", TEXT)
    write_mission_file(tmp_path, "apollo13", "AS13_TEC_textract_full_text.txt", TEXT)
    write_mission_file(tmp_path, "challenger", "108-AAG_STS-51L_Mission_Audio_transcript.txt", TEXT[:400])
    stats = p.process_all_text_data(str(tmp_path / "data_text"), update_mode="skip", batch_size=10)
    assert stats["files_processed"] == 3 and stats["errors"] == 0
    assert set(stats["missions"]) == {"apollo_11", "apollo_13", "challenger"}
    assert stats["documents_added"] == stats["total_chunks"] == p.collection.count()

    cstats = p.get_collection_stats()
    assert cstats["total_documents"] == p.collection.count()
    assert sum(cstats["missions"].values()) == cstats["total_documents"]
    assert cstats["max_chunk_length"] <= p.chunk_size
    info = p.get_collection_info()
    assert info["document_count"] == p.collection.count()
    assert info["metadata"]["embedding_model"] == "text-embedding-3-small"


def test_cli_stats_only_without_api_key(tmp_path):
    p = make_pipeline(tmp_path, name="cli_collection")
    f = write_mission_file(tmp_path, "apollo11", "a11transscript_cm_textract_full_text.txt", TEXT)
    p.add_documents_to_collection(p.process_text_file(f), f)
    env = {"PATH": "/usr/bin:/bin"}
    out = subprocess.run(
        [sys.executable, str(ROOT / "embedding_pipeline.py"), "--stats-only",
         "--chroma-dir", str(tmp_path / "chroma_db_test"), "--collection-name", "cli_collection"],
        capture_output=True, text=True, cwd=tmp_path, env=env, timeout=120,
    )
    assert out.returncode == 0, out.stderr
    assert f"total_documents: {p.collection.count()}" in out.stdout
    assert "missions: {'apollo_11'" in out.stdout
