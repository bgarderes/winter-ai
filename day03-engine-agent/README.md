# Day 3: Engine agent and 3D engine

Ask questions about a VW/Audi 1.8 8-valve with an 82 mm overbore. Claude decides which formulas to use, and Python does the math.
It also has an interactive 3D model of the engine.

**Concepts:** tool use, the agent loop, `stop_reason`, tool errors, iteration limits.

## Setup (PowerShell, from the repo root)

```powershell
cd day03-engine-agent
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Your API key goes in `.env` at the repo root: `ANTHROPIC_API_KEY=...` (see `.env.example`).

## Run

Free tests first (no API calls):

```powershell
python -m unittest -v
```

Ask the agent:

```powershell
python agent.py "What did the +1.0 mm overbore do to displacement and compression?"
```

Ask the same question without tools, to compare mental math with exact functions:

```powershell
python agent.py --no-tools
```

Open the 3D model in your browser (it needs internet to load the 3D library):

```powershell
Invoke-Item engine_3d.html
```

It uses Haiku 5.5, the cheapest model. Add `--model claude-opus-5-6` to compare, or `--max-iterations 5` for a tighter limit.

## The right answer

| | Stock 81 mm | Overbore 82 mm | Change |
|---|---|---|---|
| Displacement | 1780.9 cc | 1825.1 cc | +44.2 cc (+2.5%) |
| Compression | 10.0:1 | 10.22:1 | +0.22 |
| Ideal Otto efficiency | 60.19% | 60.54% | +0.35 points |
| Piston speed at 6000 RPM | 17.28 m/s | 17.28 m/s | none, the stroke is the same |

**This assumes the clearance volume did not change.** Different pistons, a different gasket or a machined head would change the compression.
The stock 10.0:1 is from memory, so check it against your spec sheet. To correct it, edit `ENGINE_SPECS` in `agent.py`
and `STOCK_RATIO` in `engine_3d.html`.

## How the loop works

Claude can't run code on your computer. It can only *ask* for a function call, and your program decides what happens.

1. **Call:** send the question and the list of tools.
2. **Check `stop_reason`:** `end_turn` means Claude is done. `tool_use` means it wants a function. Anything else stops the program.
3. **Run the tool:** find the Python function by name and call it with Claude's inputs.
4. **Send back** a `tool_result` with the matching `tool_use_id`, then go to 1.

Claude Code is built on the same loop, with tools such as "read file" and "run command".

**Why not let Claude do the math?** A model predicts likely text, so a multi-digit product can come out close but wrong, and look just as
confident. A function gives the same exact answer every time, and you can test it. Claude's job is choosing the right formula.

**Errors go back to Claude.** If it sends a negative bore, the tool returns the error message with `is_error: true`, and Claude can try again.

**The iteration limit** stops a confused agent from calling tools, and spending money, forever.

## Files

| File | What it does |
|---|---|
| `engine_math.py` | The formulas (no AI) |
| `agent.py` | Tool descriptions and the agent loop |
| `engine_3d.html` | The 3D model (no AI) |
| `test_engine.py` | Free tests: the formulas, and the loop with a fake Claude |
