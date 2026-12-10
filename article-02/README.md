# Article 2 experiments

`03-thinking.py` compares adaptive thinking with thinking off plus a think-first prompt on the same Haiku 5.5 math questions. Neither mode uses a JSON schema. The script reports the number of correct answers, token usage, and estimated cost per correct answer.

## Setup

Run these commands from `article-02/`. Reuse the repository’s `.venv` if it already exists.

```sh
python3 -m venv ../.venv
../.venv/bin/python -m pip install -r requirements.txt
```

Set `ANTHROPIC_API_KEY` in your shell or in the repository-root `../.env`. Each problem makes two live API calls, one per mode.

## Run the benchmark

```sh
../.venv/bin/python 03-thinking.py
../.venv/bin/python 03-thinking.py --suite hard
../.venv/bin/python 03-thinking.py --suite hard --problem "Distinct-digit multiples" --max-tokens 16384
```

The baseline has 10 problems and a 1,024-token output cap. The hard suite has 8 problems and defaults to 8,192 tokens. Use `--max-tokens` to override the cap for both modes.
