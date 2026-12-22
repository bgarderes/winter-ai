# Winter AI

I'm a mechanical engineering student at UC Riverside, learning to build with AI by making one useful project a day over winter break 2026. Each folder is a self-contained Python project with its own README.

## Projects

| Day | Project | What it does | What I learned |
|---|---|---|---|
| 1 | [Model shootout](day01-model-shootout/) | Asks three Claude models the same engine questions and compares answers, speed and cost | Messages API, tokens, cost, streaming, model choice |
| 2 | [Training log parser](day02-training-log-parser/) | Turns messy running notes into validated data, and fills a Google Sheets log from Garmin | Structured outputs, JSON schemas, few-shot examples, validation, Garmin and Google Sheets APIs |
| 3 | [Engine agent](day03-engine-agent/) | Answers engine questions by calling exact Python formulas, with an interactive 3D engine model | Tool use, the agent loop, stop_reason, tool errors, iteration limits, 3D in the browser |

What worked, what didn't and what I learned each day is in the [log](LOG.md).

## Getting started

You need Python 3 and an [Anthropic API key](https://platform.claude.com/). In PowerShell:

```powershell
git clone https://github.com/bgarderes/winter-ai.git
cd winter-ai
Copy-Item .env.example .env
```

Add your key to `.env`, then follow the README in the project's folder. Each project uses its own virtual environment.

## Tests

Days 2 and 3 have tests that make no API calls. With that project's environment active, run this in its folder:

```powershell
python -m unittest -v
```
