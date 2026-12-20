---
description: Append today's project, what worked and what didn't to LOG.md
argument-hint: "[optional notes on what worked / what didn't]"
---

Add one entry for today to `LOG.md` at the root of this repo.

## 1. Find today's project

Use the first source that works:

1. **Google Calendar**: on the calendar named "Projects", find today's event titled "AI project".
   Its description starts with a line like `Day 1 of 13 (easy): Set up your AI workbench in Claude Code`.
   Use that line for the day number and project name.
2. **Build plan doc**: the "Winter break AI build plan" artifact
   (https://claude.ai/artifact/DbHCrYthovWfsDaUcwos3v) has a table of day, date and project.
3. **Ask me**: if neither works, ask me what today's project was.

## 2. Work out what worked and what didn't

- If I wrote notes after the command, use these as the main source: $ARGUMENTS
- Otherwise, draft both lists from this conversation and today's `git log`, then show me the draft and ask
  me to confirm or edit it before you write anything.
- Keep each bullet to one line, in plain words. Include at least one thing I learned.

## 3. Append the entry

If `LOG.md` doesn't exist, create it with a first line of `# Winter break AI log`.
Then add this at the **end** of the file. Never change or delete earlier entries.

```markdown

## YYYY-MM-DD · Day N: <project name>

**What worked**
- ...

**What didn't**
- ...

**What I learned**
- ...
```

## 4. Wrap up

Show me the entry you added. Then ask if I want it committed. If I say yes, commit only `LOG.md`
with the message `Log: Day N`.
