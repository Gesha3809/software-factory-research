"""Read and edit a disposable copy of the billing project."""

from contextlib import contextmanager
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from .. import PROJECT_DIR

PATCH_INPUT = {
    "type": "object",
    "properties": {
        "file_path": {"type": "string"},
        "old_string": {"type": "string"},
        "new_string": {"type": "string"},
    },
    "required": ["file_path", "old_string", "new_string"],
    "additionalProperties": False,
}


@contextmanager
def billing_workspace():
    """Keep each experiment's edits separate from the example on disk."""
    with TemporaryDirectory() as folder:
        yield copytree(PROJECT_DIR, Path(folder) / "project")


def read_billing(workspace):
    return (workspace / "billing.py").read_text()


def apply_patch(file_path, old_string, new_string, *, workspace):
    """Replace one exact match in the experiment's copy of billing.py."""
    if file_path != "billing.py":
        raise ValueError("This experiment can only edit billing.py.")
    if not isinstance(old_string, str) or not isinstance(new_string, str):
        raise ValueError("Patch text must be strings.")
    if not old_string or old_string == new_string:
        raise ValueError("Supply nonempty old text and a different replacement.")

    path = workspace / file_path
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular billing.py file in the experiment workspace.")
    source = path.read_text()
    start = source.find(old_string)
    if start == -1 or source.find(old_string, start + 1) != -1:
        raise ValueError("old_string must match exactly once in billing.py. Include enough context.")
    end = start + len(old_string)
    path.write_text(source[:start] + new_string + source[end:])
