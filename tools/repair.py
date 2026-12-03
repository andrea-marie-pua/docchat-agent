
"""Automatically repair failing Python doctests."""

import ast
import doctest
import subprocess
import sys
from pathlib import Path
from collections import Counter

from tools.safe import is_path_safe


def run_tests(path):
    """Run verbose doctests and capture their results."""
    return subprocess.run(
        [sys.executable, "-m", "doctest", "--verbose", path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )


def extract_examples(contents):
    """Extract doctest examples without executing the file."""
    tree = ast.parse(contents)
    parser = doctest.DocTestParser()
    examples = Counter()

    for node in ast.walk(tree):
        if isinstance(node, (
            ast.Module,
            ast.FunctionDef,
            ast.AsyncFunctionDef,
            ast.ClassDef
        )):
            docstring = ast.get_docstring(node, clean=False)

            if docstring:
                for example in parser.get_examples(docstring):
                    key = (
                        example.source,
                        example.want,
                        example.exc_msg,
                        tuple(sorted(example.options.items()))
                    )
                    examples[key] += 1

    return examples


def repair(chat, path, max_rounds=5):
    """Attempt to repair a Python file while preserving its tests."""
    if not is_path_safe(path):
        return False

    file = Path(path)

    if not file.is_file():
        return False

    try:
        original = file.read_text(encoding="utf-8")
        original_examples = extract_examples(original)
    except (OSError, UnicodeError, SyntaxError, ValueError):
        return False

    result = run_tests(path)

    if result.returncode == 0:
        return True

    for _ in range(max_rounds):
        before_attempt = file.read_bytes()

        report = result.stdout + result.stderr

        chat.send_message(
            f"Repair the failing doctests in {path}.\n"
            "Preserve all original doctest examples and "
            "expected answers. Fix the implementation "
            "using the editing tools.\n\n"
            f"Doctest report:\n{report}"
        )

        try:
            current = file.read_text(encoding="utf-8")
            current_examples = extract_examples(current)

            preserved = all(
                current_examples[example] >= count
                for example, count in original_examples.items()
            )

        except (OSError, UnicodeError, SyntaxError, ValueError):
            preserved = False

        if not preserved:
            file.write_bytes(before_attempt)
            return False

        result = run_tests(path)

        if result.returncode == 0:
            return True

    return False
