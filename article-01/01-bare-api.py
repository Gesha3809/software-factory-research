"""Make one API call, then check the patch without sending feedback."""

import sys

from harness.tools.claude import ask_haiku, run_with_haiku
from harness.tools.files import apply_patch, billing_workspace, read_billing
from harness.tools.testing import run_tests


def run_bare_api(client):
    with billing_workspace() as workspace:
        # Give Haiku the full task in one call, just as the scripted loop does.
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

        # Measure what the first edit did, but don't give Haiku another attempt.
        print("3. Check: run the billing tests without sending feedback.", flush=True)
        result = run_tests(workspace)
        print(result.stdout + result.stderr, end="")
    status = "PASS" if result.returncode == 0 else "FAIL (no retry)"
    print(f"Final result: {status}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(run_with_haiku(run_bare_api))
