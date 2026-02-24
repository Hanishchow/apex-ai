import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    NVIDIA_API_KEY        = os.getenv("NVIDIA_API_KEY")
    NVIDIA_BASE_URL       = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_MODEL          = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-405b-instruct")
    DATABASE_URL          = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./apex_ai.db")
    FRONTEND_URL          = os.getenv("FRONTEND_URL", "http://localhost:5173")
    SECRET_KEY            = os.getenv("SECRET_KEY", "apex-7-secret")

    ACCURACY_EVAL_INTERVAL    = 300
    REBUILD_ACCURACY_THRESHOLD = 0.85
    MAX_REBUILDS_PER_DAY      = 10

    ALLOWED_TLDS = {
        "com", "org", "net", "edu", "gov", "mil", "int",
        "io", "ai", "dev", "app", "in", "uk", "de", "fr",
        "ca", "au", "co", "info"
    }
    BLOCKED_DOMAINS = set()

    REQUEST_TIMEOUT    = 30
    AI_RESPONSE_TIMEOUT = 60
    PERMISSION_TIMEOUT  = 300

config = Config()
