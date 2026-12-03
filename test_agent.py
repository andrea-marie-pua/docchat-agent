
import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import git
from groq.types.chat import ChatCompletionMessage

from chat import Chat
from tools.doctests import doctests
from tools.write_file import write_file
from tools.write_files import write_files
from tools.rm import rm

previous = Path.cwd()

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    try:
        os.chdir(folder)
        repo = git.Repo.init(".")

        repo.git.config("user.name", "Test User")
        repo.git.config("user.email", "test@example.com")

        Path("README.md").write_text(
            "Test repository", encoding="utf-8"
        )
        repo.git.add("README.md")
        repo.git.commit("-m", "Initial commit")

        # Test UTF-8 writing
        print(write_file("notes.txt", "Café", "Write notes"))
        assert Path("notes.txt").read_text(encoding="utf-8") == "Café"
        assert repo.head.commit.message.strip() == "[docchat] Write notes"
        print("Single-file write passed.")

        # Test batch writing
        before = len(list(repo.iter_commits()))

        print(write_files([
            {"path": "one.txt", "contents": "One"},
            {"path": "two.txt", "contents": "Two"}
        ], "Write two files"))

        assert Path("one.txt").read_text() == "One"
        assert Path("two.txt").read_text() == "Two"
        assert len(list(repo.iter_commits())) == before + 1
        print("Batch write passed.")

        # Test passing doctests
        passing = (
            'def double(x):\n'
            '    """Double a number.\n\n'
            '    >>> double(2)\n'
            '    4\n'
            '    """\n'
            '    return x * 2\n'
        )

        print(write_file("passing.py", passing, "Add passing test"))
        assert "Test passed" in doctests("passing.py")
        print("Passing doctest check passed.")

        # Test failing doctests
        failing = passing.replace(
            "return x * 2", "return x * 3"
        )

        print(write_file("failing.py", failing, "Add failing test"))
        assert "Failed example" in doctests("failing.py")
        print("Failing doctest check passed.")

        # Test unsafe paths
        before = repo.head.commit.hexsha

        print(write_files([
            {"path": "safe.txt", "contents": "Safe"},
            {"path": "../outside.txt", "contents": "Unsafe"}
        ], "Unsafe batch"))

        assert not Path("safe.txt").exists()
        assert repo.head.commit.hexsha == before
        print("Path safety check passed.")

        # Test glob deletion
        print(rm("*.txt"))
        assert not Path("one.txt").exists()
        assert not Path("two.txt").exists()
        assert repo.head.commit.message.strip() == "[docchat] rm *.txt"
        print("Glob deletion passed.")

        # Test empty deletion
        before = repo.head.commit.hexsha
        print(rm("missing*.txt"))
        assert repo.head.commit.hexsha == before
        print("Empty deletion check passed.")

        # Test AGENTS.md
        Path("AGENTS.md").write_text(
            "Always run doctests.", encoding="utf-8"
        )

        conversation = Chat()
        assert conversation.messages[0]["role"] == "system"
        assert "Always run doctests." in conversation.messages[0]["content"]
        print("AGENTS.md check passed.")

        # Test fake model editing round trip
        request = ChatCompletionMessage(
            role="assistant",
            content=None,
            tool_calls=[{
                "id": "edit-1",
                "type": "function",
                "function": {
                    "name": "write_file",
                    "arguments": (
                        '{"path": "result.txt", '
                        '"contents": "Hello", '
                        '"commit_message": "Fake model edit"}'
                    )
                }
            }]
        )

        answer = ChatCompletionMessage(
            role="assistant",
            content="File written."
        )

        client = MagicMock()
        client.chat.completions.create.side_effect = [
            MagicMock(choices=[MagicMock(message=request)]),
            MagicMock(choices=[MagicMock(message=answer)])
        ]

        with patch("chat.Groq", return_value=client):
            result = conversation.send_message("Create result.txt")

        assert result == "File written."
        assert Path("result.txt").read_text() == "Hello"

        tool_results = [
            message for message in conversation.messages
            if message["role"] == "tool"
        ]

        assert tool_results[0]["tool_call_id"] == "edit-1"
        print("Fake model editing round trip passed.")

        print("\nALL AGENT CHECKS PASSED.")

    finally:
        os.chdir(previous)
        if "repo" in locals():
            repo.close()
