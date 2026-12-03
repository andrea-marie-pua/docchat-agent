"""Write multiple files and record one Git commit."""
from pathlib import Path
import git
from tools.safe import is_path_safe
from tools.doctests import doctests


def write_files(files, commit_message):
    """Write files, commit them, and report Python doctests."""

    # Validate every path before writing anything.
    for file in files:
        path = file["path"]
        if not is_path_safe(path):
            return "Unsafe path"

        if not isinstance(file["contents"], str):
            return "Invalid contents"

        if ".git" in Path(path).parts:
            return "Unsafe path"

        if Path(path).is_dir():
            return "Cannot write to a directory"

    if not files:
        return "No files to write"

    repo = git.Repo(".")
    paths = []

    # Write all files.
    for file in files:
        path = Path(file["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file["contents"], encoding="utf-8")
        paths.append(path.as_posix())

    # Stage and commit only the requested files.
    paths = list(dict.fromkeys(paths))
    repo.git.add("--", *paths)
    repo.git.commit(
        "--only",
        "--allow-empty",
        "-m",
        f"[docchat] {commit_message}",
        "--",
        *paths
    )

    # Collect doctest reports.
    reports = ["Files written and committed."]

    for path in paths:
        if path.endswith(".py"):
            reports.append(f"\nDoctests for {path}:")
            reports.append(doctests(path))

    return "\n".join(reports)