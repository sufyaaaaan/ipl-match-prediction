from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_source_files_exist():
    for rel in ["backend/app.py", "backend/features.py", "frontend/package.json",
                "README.md", "compose.yaml", "backend/Dockerfile", "frontend/Dockerfile"]:
        assert (ROOT / rel).exists(), rel
