import hashlib
import math
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)  # embedding_pipeline writes its log file into the working directory


def fake_embed(text: str, dims: int = 64):
    """Deterministic bag-of-words embedding: similar texts get similar vectors. No network."""
    vec = [0.0] * dims
    for word in text.lower().split():
        h = int(hashlib.md5(word.encode()).hexdigest(), 16)
        vec[h % dims] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


@pytest.fixture(autouse=True)
def no_real_openai(monkeypatch):
    """Make sure no test can reach the real API by accident."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
