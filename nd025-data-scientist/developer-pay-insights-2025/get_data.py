"""Download the Stack Overflow Developer Survey 2025 results into data/.

Source: https://github.com/StackExchange/Survey (packages/archive/2025), linked
from https://survey.stackoverflow.co/. The CSV is stored with Git LFS, so it is
fetched from media.githubusercontent.com and checked against the LFS sha256.
"""
import hashlib
import urllib.request
from pathlib import Path

BASE = "https://media.githubusercontent.com/media/StackExchange/Survey/main/packages/archive/2025/"
FILES = {
    "survey_results_2025.csv": ("results.csv", "2d1f65308877282edfb4470520eabbc08cb499118432a3dcec6a66c086aa2baa"),
    "survey_schema_2025.csv": ("schema.csv", None),
}
DATA_DIR = Path(__file__).resolve().parent / "data"


def sha256(path):
    """Return the hex sha256 digest of a file."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    """Download every file that is missing and verify the results file."""
    DATA_DIR.mkdir(exist_ok=True)
    for local, (remote, expected) in FILES.items():
        target = DATA_DIR / local
        if not target.exists():
            print(f"downloading {remote} -> {target}")
            urllib.request.urlretrieve(BASE + remote, target)
        if expected and sha256(target) != expected:
            raise SystemExit(f"checksum mismatch for {target}")
    print("data ready in", DATA_DIR)


if __name__ == "__main__":
    main()
