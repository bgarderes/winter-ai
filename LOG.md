# Winter break AI log

## 2026-12-20 · Day 1: Set up your AI workbench in Claude Code

**What worked**
- Wrote CLAUDE.md describing who I am, my tools, and how I like answers
- Made the /log slash command (this entry is its first use)
- Protected my API key: .gitignore, .env.example, and a rule that stops Claude from reading .env
- Bonus: built and ran the model shootout (15 calls, about $0.09 total)
- Ran the chat stretch goal and saw input tokens grow every turn

**What didn't**
- First push failed: Claude didn't have GitHub access until I reconnected it
- git pull refused to run because my own .gitignore clashed with the new one; fixed by renaming mine
- Leftover uv files (pyproject.toml, src/, uv.lock) are still untracked and need tidying up
- Build plan said to use temperature, but current models no longer support it (effort replaces it)

**What I learned**
- Haiku was good enough for ICE midterm questions at about 1/40th of Opus's price
- The API has no memory: the whole conversation is re-sent every turn, so input tokens keep growing
- Thinking tokens are billed as output even though you don't see them
- Branches and pull requests let me review changes before they reach main
