"""Write or patch one file."""

from tools.write_files import write_files
from tools.safe import is_path_safe


def write_file(path, contents=None, commit_message="", diff=None):
    """Write or patch a file, commit, and run doctests."""

    if not is_path_safe(path):
        return "Unsafe path"

    if diff is not None:
        if contents is not None:
            return "Provide either contents or diff"

        entry = {
            "path": path,
            "diff": diff
        }

    else:
        entry = {
            "path": path,
            "contents": contents
        }

    return write_files([entry], commit_message)