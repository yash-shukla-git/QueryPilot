import os

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
GEN_MODEL = os.environ.get("GEN_MODEL", "gemini-3.5-flash-lite")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "gemini-embedding-001")
ADMIN_DSN = os.environ["ADMIN_DSN"]
READONLY_DSN = os.environ["READONLY_DSN"]
REDIS_URL = os.environ["REDIS_URL"]

EMBED_DIM = 768
TOP_K_TABLES = 6
MAX_RETRIES = 2
MAX_ROWS = 200
TIMEOUT_MS = 5000
CACHE_TTL = 3600
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", 10))
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", 300))
