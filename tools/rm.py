"""Delete matching files and commit the deletion."""
import glob
from pathlib import Path
import git
from tools.safe import is_path_safe


def rm(path):
    """Delete files matching a path or glob."""
    if not is_path_safe(path):
        return "Unsafe path"

    matches = [
        filename for filename in glob.glob(path, recursive=True)
        if Path(filename).is_file() or Path(filename).is_symlink()
    ]

    for filename in matches:
        if not is_path_safe(filename):
            return "Unsafe path"

        if ".git" in Path(filename).parts:
            return "Unsafe path"

    if not matches:
        return "No matching files"

    repo = git.Repo(".")
    tracked = set(repo.git.ls_files().splitlines())
    deleted = []

    for filename in matches:
        file = Path(filename)
        file.unlink()
        deleted.append(file.as_posix())

    tracked_deleted = [
        filename for filename in deleted if filename in tracked
    ]

    if tracked_deleted:
        repo.git.add("-u", "--", *tracked_deleted)
        repo.git.commit(
            "--only",
            "-m",
            f"[docchat] rm {path}",
            "--",
            *tracked_deleted
        )
    else:
        repo.git.commit(
            "--allow-empty",
            "--only",
            "-m",
            f"[docchat] rm {path}"
        )

    return "Deleted: " + ", ".join(deleted)
