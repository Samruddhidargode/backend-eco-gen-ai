"""
Quick script to fix all imports in backend to use absolute imports.
"""
import re
from pathlib import Path

# Map relative to absolute imports
replacements = {
    "from config import": "from backend.config import",
    "from database import": "from backend.database import",
    "from models import": "from backend.models import",
    "from models.": "from backend.models.",
    "from auth import": "from backend.auth import",
    "from services.": "from backend.services.",
    "from services import": "from backend.services import",
    "from routers import": "from backend.routers import",
}

def fix_imports(file_path):
    """Fix imports in a file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    for old, new in replacements.items():
        content = re.sub(rf'^{re.escape(old)}', new, content, flags=re.MULTILINE)
    
    if content != original:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Fixed: {file_path}")
        return True
    return False

# Find all Python files
backend_dir = Path("C:/Users/Allianz/carbon-platform/backend")
py_files = list(backend_dir.rglob("*.py"))

fixed_count = 0
for py_file in py_files:
    if "__pycache__" in str(py_file) or "venv" in str(py_file):
        continue
    if fix_imports(py_file):
        fixed_count += 1

print(f"\nFixed {fixed_count} files")
