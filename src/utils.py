"""
utils.py — Utility functions for AutoCut
"""
import uuid
import os
import shutil
import time


def generate_uuid():
    """Generate a UUID string for CapCut project elements."""
    return str(uuid.uuid4()).upper()


def generate_material_id():
    """Generate a material ID in CapCut format."""
    return str(uuid.uuid4())


def microseconds(seconds):
    """Convert seconds to microseconds (CapCut's internal time unit)."""
    return int(seconds * 1_000_000)


def seconds_from_micro(microseconds_val):
    """Convert microseconds back to seconds."""
    return microseconds_val / 1_000_000


def format_time(seconds):
    """Format seconds into HH:MM:SS.mmm string."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"


def get_capcut_projects_dir():
    """Get the default CapCut projects directory on Windows."""
    user_profile = os.environ.get("USERPROFILE", "")
    possible_paths = [
        os.path.join(user_profile, "AppData", "Local", "CapCut", "User Data", "Projects", "com.lveditor.draft"),
        os.path.join(user_profile, "Documents", "CapCut", "User Data", "Projects", "com.lveditor.draft"),
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    # Default fallback
    return possible_paths[0]


def ensure_dir(path):
    """Create directory if it doesn't exist."""
    os.makedirs(path, exist_ok=True)
    return path


def get_file_size(filepath):
    """Get file size in bytes."""
    return os.path.getsize(filepath) if os.path.exists(filepath) else 0


def format_file_size(size_bytes):
    """Format file size into human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def get_timestamp():
    """Get current timestamp in seconds."""
    return int(time.time())
