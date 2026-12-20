# CLAUDE.md

## Who I am

- I use this repo to track the AI projects I build over winter break: one folder per project.
- <!-- TODO: add a line on your background, e.g. student / role, and how much coding experience you have -->
- I learn by building. When you introduce a new concept, library, or pattern, explain it in a sentence or two.

## My tools

- **OS: Windows.** Give shell commands for PowerShell, not bash, unless a project says otherwise.
  Use Windows-style paths in instructions (`C:\Users\...`). Note when a step differs on Windows (venv activation, line endings, path separators).
- **Python**: use a virtual environment per project (`python -m venv .venv`, then `.venv\Scripts\Activate.ps1`).
  Pin dependencies in `requirements.txt`. Prefer the standard library and well-known packages.
- **Node.js**: use `npm`. Keep dependencies in `package.json`; commit `package-lock.json`.
- Never commit secrets. API keys go in a `.env` file (gitignored) and are read from environment variables.

## Project layout

- Each project lives in its own top-level folder with its own `README.md` saying what it does and how to run it.
- Update the root `README.md` with a one-line entry when a new project is added.

## How I like answers

- **Short and direct.** Lead with the answer or the fix, then the explanation if needed.
- **Runnable steps.** Give exact commands, in order, that I can copy and paste.
- **Show the code that changed**, not whole files, unless the file is new or short.
- **One recommendation**, not a list of options. Mention an alternative only if it really matters.
- **Say when you're unsure** or haven't tested something, instead of guessing.
- Keep code simple and readable over clever. Add comments only where the reason isn't obvious.
