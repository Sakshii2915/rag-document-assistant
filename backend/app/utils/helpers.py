import re
from pathlib import Path


def format_file_size(size_bytes: int) -> str:
    """Formats file size into human-readable string (KB, MB, GB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def sanitize_filename(filename: str) -> str:
    """Removes path components and characters unsafe for filesystems."""
    name = Path(filename).name
    # Strip any directory traversal or dangerous symbols
    clean = re.sub(r"[^\w\-. ]", "_", name)
    return clean or "document.pdf"
