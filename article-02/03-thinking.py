"""Run paired Haiku math tests and compare cost per correct answer."""

import argparse
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

MODEL = "claude-haiku-5-5"
EFFORT = "high"
FINAL_ANSWER_INSTRUCTION = "End your response with a line of the form Final answer: <integer>."

# Standard Claude API list prices in USD per million tokens, for these short requests.
# https://platform.claude.com/docs/en/models/haiku-5-5/overview#specifications
INPUT_PRICE = Decimal("0.10")
OUTPUT_PRICE = Decimal("0.50")

MODES = (
    ("Adaptive thinking", {"type": "adaptive", "display": "summarized"}, ""),
    ("Thinking off + think-first", {"type": "disabled"}, "Think through the problem before answering."),
)


def main(argv=None):
    """Select the experiment, run it with a shared API client, and report results."""
    suite, problems, max_tokens = parse_experiment(argv)
    print(f"{MODEL} | {suite}: {len(problems)} paired problems | {EFFORT} effort | "
          f"max_tokens={max_tokens} | no schema", flush=True)
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    with Anthropic(timeout=120, max_retries=0) as client:
        results = run_experiment(client, problems, max_tokens)
    show_summary(results)


def parse_experiment(argv):
    """Resolve the problem set and token cap before opening the API client."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=SUITES, default="baseline", help="Math problem set to run.")
    parser.add_argument("--problem", help="Run only this problem title from the selected suite.")
    parser.add_argument("--max-tokens", type=int, help="Override the output token cap for both modes.")
    args = parser.parse_args(argv)
    problems, default_cap = SUITES[args.suite]
    if args.problem is not None:
        problems = tuple(problem for problem in problems if problem[0].casefold() == args.problem.casefold())
        if not problems:
            parser.error(f"{args.problem!r} is not in the {args.suite} suite")
    if args.max_tokens is not None and args.max_tokens < 1:
        parser.error("--max-tokens must be positive")
    return args.suite, problems, args.max_tokens or default_cap


def run_experiment(client, problems, max_tokens):
    """Run each problem once per mode and group the attempts for comparison."""
    results = {label: [] for label, _, _ in MODES}
    for index, (topic, question, expected) in enumerate(problems, start=1):
        print(f"\n{index}. {topic} (expected {expected})", flush=True)
        # Alternate which mode goes first. Each request starts a fresh conversation.
        modes = MODES if index % 2 else reversed(MODES)
        for label, thinking, instruction in modes:
            attempt = run_case(client, question, expected, thinking, instruction, max_tokens=max_tokens)
            results[label].append(attempt)
            if attempt.answer is None:
                status = "UNSCORED"
            else:
                status = "PASS" if attempt.correct else "WRONG"
            print(f"  {label}: {status} ({attempt.answer}) | "
                  f"{attempt.input_tokens} input + {attempt.output_tokens} output", flush=True)
    return results


@dataclass(frozen=True)
class Attempt:
    """An answer and its token usage, even if no final answer could be scored."""

    answer: int | None
    expected: int
    input_tokens: int
    output_tokens: int

    @property
    def correct(self):
        return self.answer == self.expected


def run_case(client, question, expected, thinking, instruction, *, max_tokens):
    """Send one problem to Haiku and record the final answer and API usage."""
    prompt_parts = (question, instruction, FINAL_ANSWER_INSTRUCTION)
    prompt = "\n\n".join(part for part in prompt_parts if part)

    # The final-line instruction is just a prompt. Neither mode enforces a schema.
    response = client.messages.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        thinking=thinking,
        output_config={"effort": EFFORT},
    )
    text = "".join(block.text for block in response.content if block.type == "text")
    answer = extract_final_answer(text)
    if answer is None:
        print(f"  Unscored reply ({response.stop_reason}): {text!r}", flush=True)
    return Attempt(
        answer=answer,
        expected=expected,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )


FINAL_ANSWER_PATTERN = re.compile(
    r"(?:(?:final\s+)?answer\s*:\s*)?"
    r"(?P<number>[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+))"
    r"\.?",
    re.IGNORECASE,
)


def extract_final_answer(text):
    """Read the last line only. Return None if it doesn't state a clear integer."""
    lines = text.strip().splitlines()
    if not lines:
        return None

    final_line = lines[-1].strip().replace("**", "").replace("`", "")
    match = FINAL_ANSWER_PATTERN.fullmatch(final_line)
    return int(match["number"].replace(",", "")) if match else None


def show_summary(results):
    """Report accuracy and divide the cost of every attempt by the number correct."""
    print("\nMode                            Correct       Input   Output   Total USD   USD/correct")
    for label, attempts in results.items():
        correct = sum(attempt.correct for attempt in attempts)
        unscored = sum(attempt.answer is None for attempt in attempts)
        accuracy = f"{correct}/{len(attempts)} ({correct / len(attempts):.1%})"
        input_tokens = sum(attempt.input_tokens for attempt in attempts)
        # The API's output count already includes internal thinking tokens.
        output_tokens = sum(attempt.output_tokens for attempt in attempts)
        total_cost = (input_tokens * INPUT_PRICE + output_tokens * OUTPUT_PRICE) / 1_000_000
        cost_per_correct = f"${total_cost / correct:.9f}" if correct else "n/a"
        print(f"{label:<30} {accuracy:>13} {input_tokens:>7} {output_tokens:>8}"
              f"   ${total_cost:.9f}   {cost_per_correct:>12}")
        if unscored:
            print(f"  {unscored} unscored; counted in attempts and cost, not as correct.")

    print("\nCost per correct = estimated token cost of all attempts divided by the number correct.")


PROBLEMS = (
    ("Last digit", "What is the last digit of 7 raised to the 43rd power?", 3),
    ("GCD", "What is the greatest common divisor of 414 and 662?", 2),
    ("Modular exponent", "What is the remainder when 13 raised to the 37th power is divided by 17?", 13),
    ("Divisibility", "How many integers from 1 to 150 inclusive are divisible by exactly one of 4, 6, and 9?", 42),
    ("Letter arrangements", "How many distinct arrangements of the letters in BALLOON have the two Ls not adjacent?", 900),
    ("Probability",
     "A bag has 5 red and 4 blue balls. Draw 3 without replacement. If the probability of exactly "
     "2 red balls is written as a fraction in lowest terms, what is its numerator?", 10),
    ("Remainders",
     "What is the smallest positive integer that leaves remainders 2, 3, and 4 when divided by "
     "5, 7, and 9, respectively?", 157),
    ("Grid paths",
     "How many shortest paths from (0, 0) to (5, 4), using only unit steps east and north, "
     "avoid both (2, 2) and (4, 3)?", 32),
    ("Binary strings",
     "How many length-8 binary strings contain exactly three 1s, with no two 1s adjacent "
     "and with the first and last positions not both 1?", 16),
    ("Polynomial coefficient", "What is the coefficient of x^7 in (1 + x + x^2)^6?", 126),
)

HARD_PROBLEMS = (
    ("Constrained grid paths",
     "How many paths from (0, 0) to (8, 7), using only unit steps east and north, avoid "
     "(2, 2), (4, 3), and (6, 5), and never visit a point where y > x + 1?", 667),
    ("Binary necklaces",
     "Count binary necklaces of length 14 with exactly six 1s and no three consecutive equal "
     "digits, including across the wraparound. Identify rotations but not reflections.", 15),
    ("Permutation probability",
     "A permutation of {1, ..., 8} is chosen uniformly at random. If the probability that "
     "it has exactly two fixed points and no 2-cycles is p/q in lowest terms, what is p + q?", 10),
    ("Nested modular exponent",
     "What is the remainder when 7^(11^(13^5)) is divided by 1000?", 743),
    ("Mixed polynomial coefficient",
     "What is the coefficient of x^19 in (1 + x + x^2 + x^3 + x^4)^7 (1 + x^2)^5?", 225120),
    ("Competing coin patterns",
     "A fair coin is tossed until HHTH or TTHH first occurs as four consecutive tosses. "
     "Given that the first two tosses are HT, let p/q in lowest terms be the probability "
     "that HHTH occurs first. What is p + q?", 9),
    ("Distinct-digit multiples",
     "How many five-digit positive integers have distinct digits, are divisible by 12, "
     "and contain exactly two odd digits?", 1066),
    ("Spanning trees",
     "Take the complete bipartite graph K_{4,4} and remove the four edges of one perfect "
     "matching. How many spanning trees does the remaining graph have?", 384),
)

SUITES = {
    "baseline": (PROBLEMS, 1024),
    "hard": (HARD_PROBLEMS, 8192),
}


if __name__ == "__main__":
    main()
