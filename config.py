"""Application configuration loaded from environment variables."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = Path(os.getenv("DATABASE_PATH", DATA_DIR / "agent.db"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_OWNER = os.getenv("GITHUB_OWNER", "ashishkumar8789")
GITHUB_REPO = os.getenv("GITHUB_REPO", "credrresolver_project")
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", f"{GITHUB_OWNER}/{GITHUB_REPO}")
MAX_REPAIR_ATTEMPTS = 2

