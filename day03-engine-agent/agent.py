"""Day 3: an agent loop written by hand. Claude picks the tools, Python does the math.

python agent.py "What did the +1.0 mm overbore do to displacement and compression?"
python agent.py --no-tools      (same question, mental math only, to compare)"""

import argparse
import json
import os

import anthropic
from dotenv import load_dotenv

import engine_math

DEFAULT_QUESTION = "What did the +1.0 mm overbore do to displacement and compression?"

# The compression ratio is from memory. Check it against the spec sheet for your engine code.
ENGINE_SPECS = """The user's engine is a VW/Audi 1.8 8-valve:
- 4 cylinders, stroke 86.4 mm
- Stock bore 81.0 mm, stock compression ratio 10.0:1
- Now overbored by +1.0 mm to 82.0 mm, same stroke
- Assume the clearance volume per cylinder did not change with the overbore, because the real volumes were not measured."""

ANSWER_STYLE = """Answer in a few short sentences for a mechanical engineering student. Give before and after values with units.
State any assumption the answer depends on. If you are missing a value, say so instead of guessing."""

TOOL_RULES = """Use the tools for every calculation, including differences and percentages. Never do math in your head.
Pass tool results on to the next tool without rounding them. Round only in the final answer."""


def make_tool(name: str, description: str, properties: dict, optional: tuple = ()) -> dict:
    """A tool is just a description plus a JSON schema. This text is all Claude knows about the function."""
    return {
        "name": name,
        "description": description,
        "strict": True,  # the API makes Claude's inputs match the schema
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": [key for key in properties if key not in optional],
            "additionalProperties": False,
        },
    }


def number(description: str) -> dict:
    return {"type": "number", "description": description}


BORE = number("Cylinder diameter in mm")
STROKE = number("Piston travel in mm")
RATIO = number("Compression ratio, e.g. 10.0 for 10.0:1")

TOOLS = [
    make_tool("displacement", "Engine displacement in cc, per cylinder and total.",
              {"bore_mm": BORE, "stroke_mm": STROKE,
               "cylinders": {"type": "integer", "description": "Number of cylinders"}}),
    make_tool("clearance_volume",
              "Clearance volume per cylinder in cc, worked backwards from a known compression ratio. "
              "Use it on the stock engine to get the input that compression_ratio needs.",
              {"bore_mm": BORE, "stroke_mm": STROKE, "compression_ratio": RATIO}),
    make_tool("compression_ratio", "Compression ratio from bore, stroke and clearance volume.",
              {"bore_mm": BORE, "stroke_mm": STROKE,
               "clearance_volume_cc": number("Clearance volume of one cylinder in cc")}),
    make_tool("otto_efficiency", "Ideal air-standard Otto cycle thermal efficiency in percent.",
              {"compression_ratio": RATIO, "gamma": number("Heat capacity ratio. Leave out for air (1.4)")},
              optional=("gamma",)),
    make_tool("mean_piston_speed", "Mean piston speed in m/s at a given engine speed.",
              {"stroke_mm": STROKE, "rpm": number("Engine speed in revolutions per minute")}),
    make_tool("percent_change", "Difference and percent change between two values of the same quantity.",
              {"old": number("Value before"), "new": number("Value after")}),
]

# Only functions listed here can run, whatever name Claude asks for.
FUNCTIONS = {tool["name"]: getattr(engine_math, tool["name"]) for tool in TOOLS}


def run_tool(name: str, tool_input: dict) -> tuple[str, bool]:
    """Run one tool. Returns (text for Claude, is_error). An error is sent back, not raised, so Claude can fix its input."""
    try:
        return json.dumps(FUNCTIONS[name](**tool_input)), False
    except KeyError:
        return f"Unknown tool: {name}", True
    except (ValueError, TypeError, OverflowError) as e:
        return f"Error: {e}", True


def run_agent(client, question: str, model: str, max_iterations: int = 10, use_tools: bool = True) -> str:
    """The agent loop: call Claude, check stop_reason, run the tools, send back the results, repeat."""
    system = "\n\n".join([ENGINE_SPECS, ANSWER_STYLE] + ([TOOL_RULES] if use_tools else []))
    tool_settings = {"tools": TOOLS} if use_tools else {}
    messages = [{"role": "user", "content": question}]
    tokens_in = tokens_out = 0

    for iteration in range(1, max_iterations + 1):
        # 1. Call. The API has no memory, so the whole conversation goes along every time.
        response = client.messages.create(
            model=model,
            max_tokens=16000,
            system=system,
            messages=messages,
            thinking={"type": "adaptive", "display": "summarized"},  # lets us print a summary of the reasoning
            **tool_settings,
        )
        tokens_in += response.usage.input_tokens
        tokens_out += response.usage.output_tokens
        print(f"\n--- Round {iteration}: stop_reason = {response.stop_reason} ---")
        for block in response.content:
            if block.type == "thinking" and block.thinking:
                print(f"[thinking] {block.thinking}")

        # 2. Check stop_reason: it says why Claude stopped, and so what we should do next.
        text = "\n".join(block.text for block in response.content if block.type == "text")
        if response.stop_reason == "end_turn":
            print(f"\n{iteration} API calls, {tokens_in} input + {tokens_out} output tokens")
            return text
        if response.stop_reason != "tool_use":  # cut off or refused: the reply may be incomplete, so run nothing
            raise RuntimeError(f"Claude stopped early (stop_reason={response.stop_reason})")
        if text:
            print(f"[says] {text}")

        # 3. Run every tool Claude asked for. There can be several in one reply.
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            output, is_error = run_tool(block.name, block.input)
            arguments = ", ".join(f"{key}={value}" for key, value in block.input.items())
            print(f"[tool] {block.name}({arguments})\n       -> {output}")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,  # tells Claude which call this answers
                "content": output,
                "is_error": is_error,
            })

        # 4. Send back: Claude's own reply first, unchanged, then all results in ONE user message.
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": results})

    raise RuntimeError(f"No final answer after {max_iterations} rounds. Raise --max-iterations if the trace looks sensible.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask Claude about your engine")
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION, help="in quotes")
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--max-iterations", type=int, default=10, help="stop after this many API calls (default: 10)")
    parser.add_argument("--no-tools", action="store_true", help="make Claude do the math in its head, to compare")
    args = parser.parse_args()
    if args.max_iterations < 1:
        parser.error("--max-iterations must be at least 1")

    load_dotenv()
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("No API key found: put ANTHROPIC_API_KEY=... in the .env file at the repo root.")

    print(f"Question: {args.question}")
    try:
        answer = run_agent(anthropic.Anthropic(), args.question, args.model, args.max_iterations, not args.no_tools)
    except anthropic.AuthenticationError:
        raise SystemExit("Invalid API key: check ANTHROPIC_API_KEY in your .env file.")
    except anthropic.APIError as e:
        raise SystemExit(f"API problem: {e}")
    except RuntimeError as e:
        raise SystemExit(f"\nStopped: {e}")
    print(f"\n{answer}")


if __name__ == "__main__":
    main()
