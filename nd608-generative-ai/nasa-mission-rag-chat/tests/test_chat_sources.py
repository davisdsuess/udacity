import chat


def test_source_lines_one_per_chunk_with_distance():
    docs = {"documents": [["a", "b"]],
            "metadatas": [[{"mission": "apollo_13", "source": "pao", "chunk_index": 3},
                           {"mission": "apollo_13", "source": "tech", "chunk_index": 7}]],
            "distances": [[0.1234, 0.5]]}
    lines = chat.source_lines(docs)
    assert len(lines) == 2
    assert lines[0].startswith("**[Source 1]** apollo_13 · pao · chunk 3") and "distance 0.123" in lines[0]


def test_source_lines_empty_result():
    assert chat.source_lines(None) == [] and chat.source_lines({"documents": [[]], "metadatas": [[]]}) == []
