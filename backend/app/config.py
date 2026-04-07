from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATASET_DIR = BASE_DIR / "ai-model" / "dataset" / "raw"
WORK_DIR = BASE_DIR / "workspace"
SPLIT_DIR = WORK_DIR / "splits"
MODEL_DIR = WORK_DIR / "models"
METRICS_DIR = WORK_DIR / "metrics"
DB_PATH = WORK_DIR / "prediction_history.db"

DEFAULT_IMAGE_SIZE = 300
DEFAULT_ARCH = "efficientnet_b3"
UNCERTAINTY_THRESHOLD = 0.70
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
REPORTS_DIR = WORK_DIR / "reports"

for path in [WORK_DIR, SPLIT_DIR, MODEL_DIR, METRICS_DIR, REPORTS_DIR]:
    path.mkdir(parents=True, exist_ok=True)
