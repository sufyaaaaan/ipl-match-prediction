"""The capstone assignment prescribes a repository layout; this keeps it honest."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    "backend-php/composer.json", "backend-php/composer.lock", "backend-php/Dockerfile",
    "backend-php/.dockerignore", "backend-php/phpunit.xml", "backend-php/tests/AppTest.php",
    "ml-service/Dockerfile", "frontend/Dockerfile", "frontend/.dockerignore",
    "dataset/DATA_DICTIONARY.md", "dataset/ipl_sample_5000.csv", "dataset/scripts/make_sample.py",
    "ansible/inventory.ini", "ansible/install_monitoring.yml",
    ".github/workflows/backend-ci.yml", ".github/workflows/frontend-ci.yml",
    ".github/workflows/integration-e2e.yml",
    "paper/Journal_Manuscript.tex", "paper/references.bib", "paper/Journal_Manuscript.pdf",
    "compose.yaml", ".env.example", "README.md",
]


class CapstoneLayout(unittest.TestCase):
    def test_required_files_exist(self):
        missing = [p for p in REQUIRED if not (ROOT / p).exists()]
        self.assertEqual(missing, [])

    def test_pipelines_are_path_isolated(self):
        backend = (ROOT / ".github/workflows/backend-ci.yml").read_text()
        frontend = (ROOT / ".github/workflows/frontend-ci.yml").read_text()
        self.assertIn('"backend-php/**"', backend)
        self.assertNotIn('"frontend/**"', backend)
        self.assertIn('"frontend/**"', frontend)
        self.assertNotIn('"backend-php/**"', frontend)

    def test_deploy_is_gated_on_e2e(self):
        text = (ROOT / ".github/workflows/integration-e2e.yml").read_text()
        self.assertIn("needs: e2e", text)

    def test_env_example_covers_compose_variables(self):
        env = (ROOT / ".env.example").read_text()
        for var in ["IMAGE_TAG", "FRONTEND_PORT", "PHP_PORT", "ML_PORT", "ML_SERVICE_URL", "CORS_ORIGINS", "MODEL_PATH"]:
            self.assertIn(var + "=", env)

    def test_no_secrets_committed(self):
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        bad = [f for f in tracked if f.endswith((".pem", ".key")) or Path(f).name == ".env"]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
