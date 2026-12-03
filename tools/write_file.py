"""Write one file using the shared batch writing tool."""
from tools.write_files import write_files
from tools.safe import is_path_safe


def write_file(path, contents, commit_message):
    """Write one file, commit it, and report doctests."""
    if not is_path_safe(path):
        return "Unsafe path"

    return write_files(
        [{"path": path, "contents": contents}],
        commit_message
    )