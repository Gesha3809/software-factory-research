"""Let Haiku steer the billing repair, then independently audit where it stopped."""

import json
import sys

from harness.tools.billing import BILLING_TOOLS, execute_billing_tool
from harness.tools.claude import request_haiku, response_text, run_with_haiku
from harness.tools.files import billing_workspace
from harness.tools.testing import run_tests

TASK = (
    "In billing.py, rename Cart.total to Cart.subtotal across the cart class hierarchy and update its references. "
    "Leave Invoice.total, checkout behavior, and public export fields unchanged. Decide which tools to use and in "
    "what order. When you are done or cannot proceed, respond with a final message."
)
MAX_MODEL_CALLS = 8


def run_model_loop(client, workspace):
    """Follow the model's tool requests until it ends its turn or hits the limit."""
    messages = [{"role": "user", "content": TASK}]
    for turn in range(1, MAX_MODEL_CALLS + 1):
        reply = request_haiku(
            client, messages, max_tokens=4096, thinking={"type": "disabled"}, tools=BILLING_TOOLS,
        )
        stop_reason = reply.stop_reason
        calls = [block for block in reply.content if block.type == "tool_use"]
        if stop_reason == "tool_use" and calls:
            # Resend the assistant reply unchanged so the API can match results to its tool calls.
            messages.append({"role": "assistant", "content": reply.content})
            results = [handle_tool_call(workspace, turn, call) for call in calls]
            # The API expects tool results in the next user message, even though the script wrote them.
            messages.append({"role": "user", "content": results})
            continue

        message = response_text(reply).strip()
        print(f"{turn}. Stop ({stop_reason}): {message}", flush=True)
        return stop_reason == "end_turn" and not calls

    print(f"Stopped at the limit of {MAX_MODEL_CALLS} model calls.", flush=True)
    return False


def handle_tool_call(workspace, turn, call):
    print(f"{turn}. {call.name} {json.dumps(call.input)}", flush=True)
    result = {"type": "tool_result", "tool_use_id": call.id}
    try:
        result["content"] = execute_billing_tool(workspace, call.name, call.input)
    except (KeyError, TypeError, ValueError) as error:
        result.update(content=str(error), is_error=True)
    # Skip printing the whole file after a successful read.
    if call.name != "read_billing" or result.get("is_error"):
        print(result["content"], flush=True)
    return result


def run_experiment(client):
    with billing_workspace() as workspace:
        normal_stop = run_model_loop(client, workspace)

        # The audit grades the stopping decision. Its results never go back to Haiku.
        print("\nIndependent audit after the loop stopped:", flush=True)
        audit = run_tests(workspace)
        print(audit.stdout + audit.stderr, end="")
        print(f"Audit result: {'PASS' if audit.returncode == 0 else 'FAIL'}")
        return 0 if normal_stop and audit.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(run_with_haiku(run_experiment))
