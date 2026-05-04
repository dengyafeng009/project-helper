import os
import re
import hashlib
import shutil
from pathlib import Path
from git import Repo

from config import CLONE_DIR, MAX_FILE_SIZE

TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".vue", ".java", ".go", ".rs",
    ".c", ".cpp", ".h", ".hpp", ".rb", ".php", ".swift", ".kt", ".scala",
    ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini",
    ".xml", ".html", ".css", ".scss", ".less", ".sql", ".sh", ".bat",
    ".makefile", ".cmake", ".dockerfile", ".env", ".gitignore", ".proto",
    ".r", ".lua", ".pl", ".gradle", ".m", ".mm",
}


def url_to_hash(repo_url: str) -> str:
    return hashlib.md5(repo_url.strip().lower().encode()).hexdigest()


def extract_repo_name(repo_url: str) -> str:
    """Extract owner/repo from GitHub URL."""
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", repo_url)
    if match:
        return match.group(1)
    # fallback
    parts = repo_url.rstrip("/").rstrip(".git").split("/")
    return "/".join(parts[-2:]) if len(parts) >= 2 else parts[-1]


def clone_repo(repo_url: str) -> Path:
    """Shallow clone a GitHub repo and return its local path."""
    repo_name = extract_repo_name(repo_url)
    dir_name = repo_name.replace("/", "_") + "_" + url_to_hash(repo_url)[:8]
    target = Path(CLONE_DIR) / dir_name

    if target.exists():
        shutil.rmtree(target)

    target.parent.mkdir(parents=True, exist_ok=True)
    Repo.clone_from(repo_url, str(target), depth=1)
    return target


def get_file_tree(repo_path: Path) -> list[dict]:
    """Scan directory and return file tree metadata."""
    entries = []
    for root, dirs, files in os.walk(repo_path):
        # skip hidden dirs and common ignorable dirs
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in {
            "__pycache__", "node_modules", "venv", ".venv", "dist", "build",
            ".git", "target", ".next", ".nuxt", "vendor",
        }]
        rel_root = os.path.relpath(root, repo_path)
        if rel_root == ".":
            rel_root = ""

        for f in files:
            fpath = os.path.join(root, f)
            rel = os.path.join(rel_root, f) if rel_root else f
            ext = os.path.splitext(f)[1].lower()
            try:
                size = os.path.getsize(fpath)
            except OSError:
                size = 0
            entries.append({
                "path": rel,
                "name": f,
                "ext": ext,
                "size": size,
                "is_text": ext in TEXT_EXTENSIONS or f.lower() in {
                    "makefile", "dockerfile", "license",
                },
            })
    return entries


def read_file(repo_path: Path, filepath: str) -> str:
    """Read a file from the cloned repo, limited to MAX_FILE_SIZE."""
    full = repo_path / filepath
    if not full.exists() or not full.is_file():
        return f"[Error: file not found: {filepath}]"
    size = full.stat().st_size
    if size > MAX_FILE_SIZE:
        try:
            content = full.read_text(errors="replace")[:MAX_FILE_SIZE]
        except Exception:
            return f"[Error: cannot read file: {filepath}]"
        return content + f"\n\n... (truncated, original size: {size} bytes)"
    try:
        return full.read_text(errors="replace")
    except Exception:
        return f"[Error: cannot read file: {filepath}]"


def remove_repo(repo_path: Path):
    """Clean up cloned repo."""
    if repo_path.exists():
        shutil.rmtree(repo_path)
