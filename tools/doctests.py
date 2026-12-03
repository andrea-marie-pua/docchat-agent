"""Run verbose Python doctests."""
import subprocess
import sys
from tools.safe import is_path_safe


def doctests(path):
    """Run doctests and return the report, including failures."""
    if not is_path_safe(path):
        return "Unsafe path"

    result = subprocess.run(
        [sys.executable, "-m", "doctest", "--verbose", path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    return result.stdout + result.stderr