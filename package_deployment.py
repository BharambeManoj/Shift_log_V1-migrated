"""
Script to create the clean production deployment archive shiftlog_deployment.zip
Excludes .git, Windows .venv, node_modules, and cache files.
"""
import os
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_ZIP = BASE_DIR / "shiftlog_deployment.zip"

EXCLUDE_DIRS = {
    ".git",
    ".pytest_cache",
    "__pycache__",
    ".venv",
    "node_modules",
    ".idea",
    ".vscode",
}

EXCLUDE_FILES = {
    "shiftlog.pid",
    "shiftlog_deployment.zip",
    "package_deployment.py",
}

EXCLUDE_EXTS = {
    ".pyc",
    ".pyo",
    ".log",
}

INCLUDE_PATHS = [
    ".env",
    ".env.example",
    "run.py",
    "install_linux.sh",
    "README.md",
    "QUICK_START.md",
    "DEPLOYMENT_AUDIT_REPORT.md",
    "db_shell.py",
    "install_offline_dependencies.bat",
    "run_tests.bat",
    "start_all.bat",
    "start_backend.bat",
    "start_frontend.bat",
    "backend",
    "database",
    "deployment",
    "docs",
    "frontend/dist",
    "wheels",
]


def should_include_file(path: Path) -> bool:
    for part in path.parts:
        if part in EXCLUDE_DIRS:
            return False
    if path.name in EXCLUDE_FILES:
        return False
    if path.suffix in EXCLUDE_EXTS:
        return False
    return True


def create_deployment_zip():
    print(f"Creating production deployment archive: {OUTPUT_ZIP.name}...")
    if OUTPUT_ZIP.exists():
        OUTPUT_ZIP.unlink()

    file_count = 0
    total_size = 0

    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zipf:
        for item_name in INCLUDE_PATHS:
            item_path = BASE_DIR / item_name
            if not item_path.exists():
                print(f"[SKIP] Not found: {item_name}")
                continue

            if item_path.is_file():
                if should_include_file(item_path):
                    arcname = item_name
                    zipf.write(item_path, arcname=arcname)
                    file_count += 1
                    total_size += item_path.stat().st_size
            elif item_path.is_dir():
                for root, dirs, files in os.walk(item_path):
                    # Filter out excluded directories in-place
                    dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
                    for f in files:
                        file_p = Path(root) / f
                        if should_include_file(file_p):
                            rel_path = file_p.relative_to(BASE_DIR)
                            zipf.write(file_p, arcname=str(rel_path).replace("\\", "/"))
                            file_count += 1
                            total_size += file_p.stat().st_size

    zip_size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    uncompressed_mb = total_size / (1024 * 1024)
    print(f"[SUCCESS] Packaged {file_count} files into {OUTPUT_ZIP.name}")
    print(f"          Uncompressed: {uncompressed_mb:.2f} MB")
    print(f"          Compressed:   {zip_size_mb:.2f} MB")


if __name__ == "__main__":
    create_deployment_zip()
