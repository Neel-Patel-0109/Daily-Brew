"""baseline.py: Naive Brew Buddy baseline that sends the whole knowledge base every time."""

import argparse
import glob
import json
import os
import time
from typing import Dict, List, Tuple

import config
import llm_client


def load_kb(kb_glob: str = config.KB_GLOB) -> str:
    """Load every knowledge-base YAML entry from /kb in deterministic sorted order."""
    paths = sorted(glob.glob(kb_glob))
    if not paths:
        raise FileNotFoundError(
            f"No knowledge base files found matching '{kb_glob}'."
        )

    parts: List[str] = []
    for path in paths:
        with open(path, "r", encoding="utf-8") as fh:
            content = fh.read().strip()
        if content:
            parts.append(content)

    if not parts:
        raise ValueError(f"All knowledge base files matching '{kb_glob}' are empty.")

    return "\n\n".join(parts) + "\n"


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system: str, user: str) -> Tuple[str, int, int]:
    """Call the configured Groq LLM and return (answer_text, input_tokens, output_tokens)."""
    return llm_client.call_llm(system=system, user=user)


def answer(question: str) -> Dict[str, object]:
    """Run the naive baseline workflow for a single customer question."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string.")

    kb = load_kb()
    start = time.perf_counter()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question.strip())
    latency_s = round(time.perf_counter() - start, 2)

    return {
        "question": question.strip(),
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": latency_s,
    }


def run_evaluation(
    questions_path: str = config.EVAL_QUESTIONS_PATH,
    output_path: str = config.BASELINE_RESULTS_PATH,
) -> List[Dict[str, object]]:
    """Run baseline against eval/questions.txt and save results_baseline.json."""
    if not os.path.exists(questions_path):
        raise FileNotFoundError(
            f"Questions file not found at '{questions_path}'. "
            "Create eval/questions.txt before running full evaluation, or pass --question for a single query."
        )

    with open(questions_path, "r", encoding="utf-8") as fh:
        questions = [line.strip() for line in fh if line.strip()]

    if not questions:
        raise ValueError(f"Questions file '{questions_path}' contains no questions.")

    results = [answer(q) for q in questions]
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)

    print("done:", len(results), "questions")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Daily Brew baseline Brew Buddy.")
    parser.add_argument(
        "--question",
        type=str,
        default=None,
        help="Run a single question instead of eval/questions.txt.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=config.BASELINE_RESULTS_PATH,
        help="Path to save JSON output.",
    )
    args = parser.parse_args()

    if args.question is not None:
        result = answer(args.question)
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump([result], fh, indent=2, ensure_ascii=False)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        run_evaluation(output_path=args.output)
