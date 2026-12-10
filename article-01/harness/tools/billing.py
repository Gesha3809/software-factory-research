"""Expose a small set of billing tools to the model."""

from .files import PATCH_INPUT, apply_patch, read_billing
from .testing import run_tests

NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}

BILLING_TOOLS = [
    {
        "name": "read_billing",
        "description": "Read the current billing.py.",
        "input_schema": NO_ARGUMENTS,
    },
    {
        "name": "apply_patch",
        "description": (
            "Replace one exact snippet in billing.py. Copy old_string from the current file "
            "with enough surrounding text to match once. Use new_string for the replacement, "
            "including any surrounding code that should remain unchanged."
        ),
        "input_schema": PATCH_INPUT,
    },
    {
        "name": "run_billing_tests",
        "description": "Run the billing unit tests against the current file and return the actual results.",
        "input_schema": NO_ARGUMENTS,
    },
]


def execute_billing_tool(workspace, name, arguments):
    """Dispatch a tool the model requested, restricted to this workspace."""
    if name == "read_billing":
        return read_billing(workspace)
    if name == "apply_patch":
        apply_patch(workspace=workspace, **arguments)
        return "Applied the replacement in billing.py."
    if name == "run_billing_tests":
        result = run_tests(workspace)
        return f"Test exit status: {result.returncode}\n{result.stdout}{result.stderr}".rstrip()
    raise ValueError(f"Unknown billing tool: {name}")
