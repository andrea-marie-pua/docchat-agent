
"""Write or patch files in one Git commit."""

from pathlib import Path
import subprocess
import tempfile
import os
import git

from tools.safe import is_path_safe
from tools.doctests import doctests


def apply_diff(path, diff):
    """Validate a unified diff and return the patched contents."""
    original = Path(path)

    if not original.is_file():
        raise ValueError("Patch requires an existing file")

    if not isinstance(diff, str):
        raise ValueError("Invalid diff")

    # Validate the original UTF-8 text.
    original.read_text(encoding="utf-8")

    normalized = original.as_posix()

    lines = diff.splitlines()

    headers = [
        line for line in lines
        if line.startswith("--- ") or line.startswith("+++ ")
    ]

    expected = [
        f"--- a/{normalized}",
        f"+++ b/{normalized}"
    ]

    if headers != expected:
        raise ValueError("Patch filename does not match requested path")

    # Reject unsupported patch operations.
    forbidden = (
        "new file mode",
        "deleted file mode",
        "rename from",
        "rename to",
        "copy from",
        "copy to",
        "GIT binary patch",
        "Binary files",
        "old mode",
        "new mode"
    )

    if any(line.startswith(forbidden) for line in lines):
        raise ValueError("Unsupported patch operation")

    for line in lines:
        if line.startswith("diff --git "):
            if line != f"diff --git a/{normalized} b/{normalized}":
                raise ValueError("Mismatched patch filename")

    # Test and apply the patch to a temporary copy.
    # The real file remains unchanged during validation.
    with tempfile.TemporaryDirectory(
        ignore_cleanup_errors=True
    ) as folder:

        target = Path(folder) / normalized
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original.read_bytes())

        patch_text = diff
        if not patch_text.endswith("\n"):
            patch_text += "\n"

        environment = os.environ.copy()

        for key in (
            "GIT_DIR",
            "GIT_WORK_TREE",
            "GIT_INDEX_FILE"
        ):
            environment.pop(key, None)

        check = subprocess.run(
            ["git", "apply", "--check", "-"],
            input=patch_text.encode("utf-8"),
            capture_output=True,
            cwd=folder,
            env=environment
        )

        if check.returncode != 0:
            raise ValueError(
                check.stderr.decode("utf-8", errors="replace")
            )

        result = subprocess.run(
            ["git", "apply", "-"],
            input=patch_text.encode("utf-8"),
            capture_output=True,
            cwd=folder,
            env=environment
        )

        if result.returncode != 0:
            raise ValueError(
                result.stderr.decode("utf-8", errors="replace")
            )

        contents = target.read_bytes()
        contents.decode("utf-8")
        return contents


def write_files(files, commit_message):
    """Write or patch multiple files in a single commit."""
    if not files:
        return "No files to write"

    prepared = {}
    seen = set()

    # Validate every entry before editing any real file.
    try:
        for file in files:
            path = file["path"]

            if not is_path_safe(path):
                return "Unsafe path"

            target = Path(path)

            if ".git" in target.parts:
                return "Unsafe path"

            if target.is_dir():
                return "Cannot write to a directory"

            resolved = target.resolve()

            if resolved in seen:
                return "Duplicate file path"

            seen.add(resolved)

            has_contents = "contents" in file
            has_diff = "diff" in file

            if has_contents == has_diff:
                return "Provide either contents or diff"

            if has_diff:
                prepared[target.as_posix()] = apply_diff(
                    path, file["diff"]
                )

            else:
                contents = file["contents"]

                if not isinstance(contents, str):
                    return "Invalid contents"

                prepared[target.as_posix()] = contents.encode(
                    "utf-8"
                )

        # Reject conflicting file and directory paths.
        destinations = [
            Path(path).resolve() for path in prepared
        ]

        for destination in destinations:
            for parent in destination.parents:
                if parent in destinations:
                    return "Conflicting file paths"

                if parent.exists() and not parent.is_dir():
                    return "Invalid parent directory"

    except (KeyError, TypeError, ValueError,
            OSError, UnicodeError) as error:
        return f"Edit failed: {error}"

    # All entries have now passed validation.
    with git.Repo(".") as repo:
        paths = list(prepared)

        for path, contents in prepared.items():
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(contents)

        repo.git.add("--", *paths)

        repo.git.commit(
            "--only",
            "--allow-empty",
            "-m",
            f"[docchat] {commit_message}",
            "--",
            *paths
        )

    reports = ["Files written and committed."]

    for path in paths:
        if path.endswith(".py"):
            reports.append(f"\nDoctests for {path}:")
            reports.append(doctests(path))

    return "\n".join(reports)
