
"""Test Project 4 extra-credit features."""

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import git

from tools.write_file import write_file
from tools.write_files import write_files
from tools.repair import repair


previous = Path.cwd()

with tempfile.TemporaryDirectory(
    ignore_cleanup_errors=True
) as folder:

    try:
        os.chdir(folder)
        repo = git.Repo.init(".")

        repo.git.config("user.name", "Test User")
        repo.git.config("user.email", "test@example.com")

        Path("README.md").write_text(
            "Extra credit tests", encoding="utf-8"
        )

        repo.git.add("README.md")
        repo.git.commit("-m", "Initial commit")

        # Create a file to patch.
        write_file(
            "notes.txt",
            "first\nold\nlast\n",
            "Create notes"
        )

        diff = (
            "--- a/notes.txt\n"
            "+++ b/notes.txt\n"
            "@@ -1,3 +1,3 @@\n"
            " first\n"
            "-old\n"
            "+new\n"
            " last\n"
        )

        print(write_file(
            "notes.txt",
            commit_message="Patch notes",
            diff=diff
        ))

        assert Path("notes.txt").read_text(
            encoding="utf-8"
        ) == "first\nnew\nlast\n"

        print("Single-file patch passed.")

        # Test mixed batch.
        second_diff = diff.replace("-old", "-new")
        second_diff = second_diff.replace("+new", "+updated")

        before = len(list(repo.iter_commits()))

        print(write_files([
            {
                "path": "notes.txt",
                "diff": second_diff
            },
            {
                "path": "created.txt",
                "contents": "Created"
            }
        ], "Mixed batch"))

        assert Path("created.txt").read_text() == "Created"
        assert "updated" in Path("notes.txt").read_text()
        assert len(list(repo.iter_commits())) == before + 1

        print("Mixed batch passed.")

        # Test invalid patch with no partial writes.
        before = repo.head.commit.hexsha
        old_contents = Path("notes.txt").read_bytes()

        print(write_files([
            {
                "path": "should_not_exist.txt",
                "contents": "Unsafe batch"
            },
            {
                "path": "notes.txt",
                "diff": diff
            }
        ], "Invalid patch"))

        assert not Path("should_not_exist.txt").exists()
        assert Path("notes.txt").read_bytes() == old_contents
        assert repo.head.commit.hexsha == before

        print("Invalid patch protection passed.")

        # Repair tests.
        broken = (
            'def double(x):\n'
            '    """Double a number.\n\n'
            '    >>> double(2)\n'
            '    4\n'
            '    """\n'
            '    return x * 3\n'
        )

        fixed = broken.replace(
            "return x * 3",
            "return x * 2"
        )

        Path("broken.py").write_text(
            broken, encoding="utf-8"
        )

        chat = MagicMock()

        def fix_file(message):
            assert "broken.py" in message
            assert "Failed example" in message

            return write_file(
                "broken.py",
                fixed,
                "Repair function"
            )

        chat.send_message.side_effect = fix_file

        assert repair(chat, "broken.py") is True
        assert chat.send_message.call_count == 1

        print("Automatic repair passed.")

        # Already passing: no model calls.
        chat = MagicMock()

        assert repair(chat, "broken.py") is True
        chat.send_message.assert_not_called()

        print("Already-passing repair check passed.")

        # Zero rounds.
        Path("broken.py").write_text(
            broken, encoding="utf-8"
        )

        chat = MagicMock()

        assert repair(chat, "broken.py", 0) is False
        chat.send_message.assert_not_called()

        print("Zero-round check passed.")

        # Reject a changed expected answer.
        chat = MagicMock()

        def cheat(message):
            changed = broken.replace(
                "    4\n", "    6\n"
            )

            return write_file(
                "broken.py",
                changed,
                "Change expected answer"
            )

        chat.send_message.side_effect = cheat

        assert repair(chat, "broken.py") is False

        assert Path("broken.py").read_text(
            encoding="utf-8"
        ) == broken

        print("Original test protection passed.")

        print("\nALL EXTRA CREDIT CHECKS PASSED.")

    finally:
        os.chdir(previous)
        if "repo" in locals():
            repo.close()
