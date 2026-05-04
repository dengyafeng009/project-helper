import os

# Database
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = f"sqlite+aiosqlite:///{os.path.join(BASE_DIR, 'project_helper.db')}"

# Git clone
CLONE_DIR = os.path.join(BASE_DIR, "cloned_repos")

# NewAPI (OpenAI 兼容网关)
NEWAPI_API_KEY = os.environ.get("NEWAPI_API_KEY", "xxx")
NEWAPI_BASE_URL = os.environ.get("NEWAPI_BASE_URL", "xxx")
NEWAPI_MODEL = os.environ.get("NEWAPI_MODEL", "glm-5.1")

# File limits
MAX_FILE_SIZE = 100 * 1024  # 100KB
MAX_FILES_ANALYZE = 50
