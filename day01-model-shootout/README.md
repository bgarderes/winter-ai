# Day 1: Model shootout on ICE questions

Sends the same five internal combustion engine questions to Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5,
and saves each answer with its token counts, speed and cost to `results.csv`.

**Concepts:** the Messages API, system prompts, `max_tokens`, effort, streaming, and how price and quality trade off by model.

## Setup (PowerShell, from the repo root)

```powershell
cd day01-model-shootout
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Your API key goes in `.env` at the repo root: `ANTHROPIC_API_KEY=...` (see `.env.example`).

## Run

```powershell
python shootout.py
```

One run makes 15 API calls and costs a few cents.

Stretch goal: a chat in the terminal that remembers the conversation. Watch the input token count grow each turn.

```powershell
python chat.py claude-haiku-5-5
```

## Files

| File | What it does |
|---|---|
| `shootout.py` | Runs the 5 questions × 3 models and writes `results.csv` |
| `chat.py` | Multi-turn terminal chat that prints token usage after each reply |
| `requirements.txt` | Pinned Python packages |
