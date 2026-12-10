"""Show how a failing test becomes context for the next model call."""

import sys

from harness.tools.claude import ask_haiku, run_with_haiku
from harness.tools.files import apply_patch, billing_workspace, read_billing
from harness.tools.testing import run_tests


def run_loop(client):
    """Gather context, act, verify, and retry once using the test error."""
    with billing_workspace() as workspace:
        # Give Haiku the same full rename task as the 01-bare-api.py example.
        task = (
            "Rename method Cart.total to Cart.subtotal across the cart class hierarchy. "
            "Update all references to the cart method. Preserve billing behavior, including "
            "the public export field names and Invoice.total."
        )
        print("1. Gather context: send Haiku the whole billing.py file.", flush=True)
        edits = ask_haiku(client, read_billing(workspace), task)

        print("2. Act: apply the proposed edits to a temporary copy.", flush=True)
        for edit in edits:
            apply_patch(workspace=workspace, **edit)

        # Verify the full task before deciding if Haiku needs another attempt.
        print("3. Verify: run the billing tests.", flush=True)
        first_test = run_tests(workspace)
        print(first_test.stdout + first_test.stderr, end="")
        if first_test.returncode == 0:
            print("Final result: PASS (no retry needed)")
            return 0

        failed_source = read_billing(workspace)

    # Ask for a replacement patch against the original so a wrong rename can also be undone.
    retry_task = f"""{task}

The first attempt produced this file:

```python
{failed_source}```

Here is the actual test output from that attempt:

{first_test.stdout}{first_test.stderr}

Return a complete replacement edit list against the original file printed below.
"""
    with billing_workspace() as workspace:
        print("4. Repeat: send the failed edit and test output to Haiku.", flush=True)
        follow_up_edits = ask_haiku(client, read_billing(workspace), retry_task)
        for edit in follow_up_edits:
            apply_patch(workspace=workspace, **edit)

        # Check the rename and both checkout and export compatibility.
        print("5. Verify again: rerun the billing tests.", flush=True)
        final_test = run_tests(workspace)
        print(final_test.stdout + final_test.stderr, end="")
        status = "PASS" if final_test.returncode == 0 else "FAIL"
        print(f"Final result: {status}")
        return final_test.returncode


if __name__ == "__main__":
    sys.exit(run_with_haiku(run_loop))
