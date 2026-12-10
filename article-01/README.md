# Article 1 experiments

The first two examples use Claude Haiku 5.5 and start with the same request. Rename `Cart.total` to `Cart.subtotal` across the cart class hierarchy, update its references, and preserve checkout, `Invoice.total`, and the public export fields. A discounted cart and a credited invoice both override `total`, but only the cart override should change.

Saved reports expose the difference between a public column and the method used to calculate it. Cart reports still request `total` and `item_count`. Invoice reports can request `subtotal` and `total` as separate columns. After the refactor, both layouts must keep their column names, order, and values.

Both scripts disable thinking and use `output_config.format` to require a JSON edit list. Each edit supplies a file path, the exact text to find, and its replacement. The scripts reject missing or ambiguous matches.

```json
{
  "edits": [
    {
      "file_path": "billing.py",
      "old_string": "    return Invoice(cart.total(), shipping)",
      "new_string": "    return Invoice(cart.subtotal(), shipping)"
    }
  ]
}
```

## Setup

Run these commands from `article-01/`. If the research repo already has a `.venv`, skip the first command.

```sh
python3 -m venv ../.venv
../.venv/bin/python -m pip install -r requirements.txt
```

Set `ANTHROPIC_API_KEY` in your shell or in `../.env` at the research repo root. The scripts make live API calls and test patches in temporary copies. They don’t change the files in `project/`.

## 1. Bare API call

```sh
../.venv/bin/python 01-bare-api.py
```

The script makes one model call and runs the billing tests. It reports the result without giving Haiku another attempt.

## 2. Agent loop

```sh
../.venv/bin/python 02-agent-loop.py
```

The loop starts with the same request and runs the same tests. If the first patch passes, the loop stops after one call. If a test fails, the loop sends the failed version and the test output to Haiku. It applies the replacement patch to a fresh copy so the model can correct both missed and mistaken renames, then reruns the tests.

## 3. Model-steered billing loop

```sh
../.venv/bin/python 03-model-steered.py
```

Haiku gets the full rename goal, not a staged first edit. It chooses whether to read, edit, run tests, or finish. The script prints its choices, then independently runs the tests on the final workspace. This last audit is not sent back to Haiku, so it cannot change how the model decided to stop.

The thinking benchmark lives in [Article 2](../article-02/README.md).
