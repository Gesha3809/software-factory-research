"""Open the API client and send requests to Haiku."""

import json
import sys

from anthropic import Anthropic
from dotenv import load_dotenv

from .. import REPO_DIR
from .files import PATCH_INPUT

MODEL = "claude-haiku-5-5"


EDIT_LIST_FORMAT = {
    "type": "json_schema",
    "schema": {
        "type": "object",
        "properties": {"edits": {"type": "array", "items": PATCH_INPUT}},
        "required": ["edits"],
        "additionalProperties": False,
    },
}


def haiku_client(*, timeout=None):
    load_dotenv(REPO_DIR / ".env")
    options = {} if timeout is None else {"timeout": timeout}
    return Anthropic(max_retries=0, **options)


def request_haiku(client, messages, *, max_tokens, thinking, **options):
    """Send one request. The caller decides whether and how to continue."""
    return client.messages.create(
        model=MODEL, messages=messages, max_tokens=max_tokens, thinking=thinking, **options,
    )


def response_text(reply):
    return "".join(block.text for block in reply.content if block.type == "text")


def ask_haiku(client, source, task):
    """Ask for exact text replacements without letting the model edit files directly."""
    prompt = f"""{task}

Return an edit list with file_path, old_string, and new_string for each replacement.
Use billing.py for file_path. Copy old_string exactly, including indentation and
enough surrounding code for it to match once. Use new_string for the replacement
code, including any surrounding code that should remain unchanged. The harness
applies the edits in the order you list them.

billing.py:
```python
{source}```"""

    reply = request_haiku(
        client,
        [{"role": "user", "content": prompt}],
        max_tokens=4096,
        thinking={"type": "disabled"},
        output_config={"format": EDIT_LIST_FORMAT},
    )
    text = "\n".join(block.text for block in reply.content if block.type == "text")
    try:
        edits = json.loads(text)["edits"]
        if isinstance(edits, list):
            return edits
    except (ValueError, KeyError, TypeError):
        pass
    raise ValueError(f"Haiku did not return an edit list (stop reason: {reply.stop_reason}).")


def run_with_haiku(workflow):
    """Open the API client and return the workflow's exit code."""
    with haiku_client() as client:
        try:
            return workflow(client)
        except ValueError as error:
            print(f"Final result: FAIL — {error}", file=sys.stderr)
            return 1
