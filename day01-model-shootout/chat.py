"""Day 1 stretch: a terminal chat that keeps history.
Watch the input tokens grow every turn: the whole conversation is re-sent each time.

Run:  python chat.py                     (uses Opus)
      python chat.py claude-haiku-5-5    (cheaper while you experiment)
Type 'quit' to exit."""

import sys

import anthropic
from dotenv import load_dotenv

load_dotenv()

model = sys.argv[1] if len(sys.argv) > 1 else "claude-opus-5-5"
client = anthropic.Anthropic()

# The API has no memory. This list IS the conversation, and we send all of it every turn.
messages = []

print(f"Chatting with {model}. Type 'quit' to exit.\n")
while True:
    user_text = input("You: ").strip()
    if user_text.lower() in ("quit", "exit"):
        break
    if not user_text:
        continue

    messages.append({"role": "user", "content": user_text})

    print("Claude: ", end="", flush=True)
    with client.messages.stream(
        model=model,
        max_tokens=16000,
        system="You are a friendly tutor for a mechanical engineering student. Keep answers short.",
        output_config={"effort": "low"},  # chat doesn't need deep reasoning
        messages=messages,
    ) as stream:
        for text_piece in stream.text_stream:
            print(text_piece, end="", flush=True)
        response = stream.get_final_message()

    # Save the whole reply (all its blocks, not just the text) so the next turn has the full history.
    messages.append({"role": "assistant", "content": response.content})

    usage = response.usage
    print(f"\n   [turn {len(messages) // 2}: input {usage.input_tokens} tokens, "
          f"output {usage.output_tokens} tokens]\n")
