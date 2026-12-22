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

## 2026-12-21 · Day 2: Training-log parser

**What worked**
- Built a parser that turns messy run notes into validated rows in training_log.csv, then tested it and it worked
- Added an importer that reads my real Google Sheets training log, plus a weekly mileage summary
- Switched the model from Opus to Haiku to make runs much cheaper
- Bonus: built fill_log.py to fill the log from Garmin, with a script to run it every Saturday at 9 PM

**What didn't**
- My sheet's data was messier than expected: some tabs had wrong dates, and the pace column mixed paces, splits and race times
- git pull refused to run because I had uncommitted edits in two files; git stash is the fix
- The Garmin script was built without my logins, so it was only tested with fake runs at first

**What I learned**
- Structured outputs guarantee the shape of the reply, not that it's true, so I still validate every value
- Few-shot examples show the model how to handle tricky cases, like a 5k time that looks like a pace
- Not everything needs AI: plain rules are free and easier to test when the data is already structured
- A script that runs unattended needs safe defaults and a log file, because it can't ask me questions

## 2026-12-22 · Day 3: EA827 engine-calc agent, hand-built loop

**What worked**
- Built an agent that answers questions about my 82 mm overbore by calling Python functions
- Wrote the agent loop without a helper library: call, check stop_reason, run the tool, send back tool_result, repeat
- Got the overbore answer: +44.2 cc (1780.9 to 1825.1 cc) and compression from 10.0 to about 10.22:1
- Did both stretch goals: every tool call is printed, and the loop stops after 10 rounds
- Bonus: made an interactive 3D engine with moving pistons, valves and cam, plus bore, stroke and RPM sliders

**What didn't**
- Activating .venv failed with a confusing "module could not be loaded" error, because I hadn't created it yet
- The live agent couldn't be tested in the cloud session (no API key there), so I had to test it on my computer
- Stock compression (10.0:1) and rod length are from Claude's memory and still need checking against a spec sheet

**What I learned**
- Claude never runs my code: it asks for a function call, and my program runs it and sends back the result
- stop_reason drives the loop: tool_use means run the tool and go again, end_turn means done
- Exact functions are safer than mental math, because a model predicts likely digits and can sound confident when wrong (I haven't compared the two with --no-tools yet)
- An overbore changes displacement and compression but not piston speed, which depends only on stroke and RPM
