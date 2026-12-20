"""Day 1: send the same ICE questions to Haiku, Sonnet and Opus, and log
each answer with its tokens, latency and cost to results.csv."""

import csv
import time
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()  # reads ANTHROPIC_API_KEY from your .env file

# Prices in US dollars per 1 million tokens: (input, output).
# Check https://platform.claude.com/docs/en/about-claude/pricing because prices change. Haiku's price is for prompts under 100K tokens.
MODELS = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}

SYSTEM_PROMPT = (
    "You are a teaching assistant for an undergraduate internal combustion engines course. "
    "Answer like a strong midterm answer: correct, concise, under 150 words. "
    "Include the key equation when one applies."
)

QUESTIONS = [
    "At the same compression ratio, which is more efficient, the ideal Otto or the ideal Diesel cycle? "
    "Why are real diesel engines usually more efficient anyway?",
    "What does a narrowband lambda (O2) sensor actually measure, and what voltage does it output "
    "for rich and lean mixtures?",
    "Why does exhaust gas recirculation (EGR) lower NOx emissions?",
    "Define volumetric efficiency and name three things that lower it in a naturally aspirated engine.",
    "What is engine knock, and why does higher-octane fuel let you run more spark advance?",
]

RESULTS_FILE = Path(__file__).parent / "results.csv"

client = anthropic.Anthropic()


def ask(model: str, question: str) -> dict:
    """Send one question to one model and return the answer plus measurements."""
    start = time.perf_counter()
    first_token_time = None

    # Streaming: text arrives in small pieces as the model writes it,
    # so we can measure how long until the first word appears.
    with client.messages.stream(
        model=model,
        max_tokens=16000,  # a ceiling, not a target: the model stops when it's done
        system=SYSTEM_PROMPT,
        output_config={"effort": "medium"},  # same effort for every model, for a fair test
        messages=[{"role": "user", "content": question}],
    ) as stream:
        for _text_piece in stream.text_stream:
            if first_token_time is None:
                first_token_time = time.perf_counter()
        response = stream.get_final_message()

    end = time.perf_counter()

    # The reply is a list of blocks (thinking, text, ...). Keep only the text.
    answer = "".join(block.text for block in response.content if block.type == "text")

    usage = response.usage
    thinking_tokens = usage.output_tokens_details.thinking_tokens if usage.output_tokens_details else 0
    input_price, output_price = MODELS[model]
    cost = (usage.input_tokens * input_price + usage.output_tokens * output_price) / 1_000_000

    return {
        "answer": answer,
        "stop_reason": response.stop_reason,  # "end_turn" means it finished normally
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,  # includes thinking tokens
        "thinking_tokens": thinking_tokens,
        "time_to_first_token_s": round(first_token_time - start, 2) if first_token_time else None,
        "total_time_s": round(end - start, 2),
        "cost_usd": round(cost, 6),
    }


def main():
    rows = []
    for model in MODELS:
        for number, question in enumerate(QUESTIONS, start=1):
            print(f"{model}  Q{number} ...", end=" ", flush=True)
            row = {"timestamp": datetime.now().isoformat(timespec="seconds"),
                   "model": model, "question_number": number, "question": question}
            try:
                row.update(ask(model, question))
                print(f"{row['total_time_s']} s, ${row['cost_usd']:.4f}")
            except anthropic.AuthenticationError:
                print("\nYour API key was rejected. Check ANTHROPIC_API_KEY in your .env file.")
                return
            except anthropic.APIError as error:
                # Record the failure and keep going with the other questions.
                print(f"failed: {error}")
                row["stop_reason"] = f"error: {error}"
            rows.append(row)

    # utf-8-sig lets Excel on Windows show special characters correctly.
    columns = ["timestamp", "model", "question_number", "question", "answer", "stop_reason",
               "input_tokens", "output_tokens", "thinking_tokens",
               "time_to_first_token_s", "total_time_s", "cost_usd"]
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved {len(rows)} rows to {RESULTS_FILE.name}")
    for model in MODELS:
        model_rows = [r for r in rows if r["model"] == model and "cost_usd" in r]
        total_cost = sum(r["cost_usd"] for r in model_rows)
        avg_time = sum(r["total_time_s"] for r in model_rows) / max(len(model_rows), 1)
        print(f"  {model:20}  total ${total_cost:.4f}   average {avg_time:.1f} s per answer")


if __name__ == "__main__":
    main()
