import shutil
from pathlib import Path

def clear_python_cache():
    """Finds and deletes all __pycache__ folders inside the project."""
    project_root = Path(__file__).resolve().parent.parent # Adjust to match root
    for cache_folder in project_root.rglob('__pycache__'):
        shutil.rmtree(cache_folder)
        print(f"Purged cache directory: {cache_folder}")

if __name__ == '__main__':
    clear_python_cache()
