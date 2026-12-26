# Little Big Adventure 2 remaster

New 3D rooms, props and characters drawn by the Classic Community engine, one scenario at a time. The game underneath stays the original. The user speaks Spanish: answer in Spanish, and write files in English.

## Start of a session

1. Read the last entry of [the journal](remaster-journal.md) (`tail -c 5000 remaster-journal.md`) and your task's card in [the plan](lba2-classic-community/docs/plan/remaster-plan.md) (`grep -n -A8 "<ID>"`). Read more only if they send you there. Older entries are in [the archive](remaster-journal-archive.md): search it, do not read it whole.
2. Commands for building, testing, baking and delegating are in [remaster-tools/README.md](remaster-tools/README.md). Do not work them out again.
3. For engine code follow [the engine's AGENTS.md](lba2-classic-community/AGENTS.md): "Never", "Code conventions" and the row of "When modifying X, do Y" that applies.
4. Check that no other run is on the same task or files. Skip completed IDs.

## Who does what

The user has asked for this work to be delegated, so launching these agents needs no further permission. Say which one is doing what.

| Role | Who | How | Work |
|---|---|---|---|
| Director | Opus 5.6, medium | the session itself | Plan, briefs, review, integration, checks in the game, journal, commits, talking to the user |
| Code | GPT-6.2 Sol, medium | `delegate.py run NAME code` | Tools, tests, scripts, docs, engine changes with a clear design |
| Code with the game | Sonnet 5.6, medium | agent `coder` | The same when it must run the game or read its data files, or the ChatGPT quota is spent |
| Hard engine code | GPT-6.3 Astra, high | `delegate.py run NAME hard` | Renderer, depth, faults without a known cause |
| 3D | GPT-6.3 Astra, medium | `delegate.py run NAME model --with FILES` | Props and rooms after captures and models of the original. It writes the Blender script; the director bakes it |
| 3D, the hardest | Opus 5.6, medium | agent `modeler` | Characters and faces, pieces that need many looks at a bake, or no ChatGPT quota |
| Images | GPT-6.2 Sol, medium | `delegate.py run NAME image` | Textures, paintings, posters, concept pictures |

- The director goes up to high effort only to change the plan, to design something the engine lacks, or when one fix has already failed. Then back to medium.
- Do it yourself when it takes under about ten calls. A brief and a review cost more than that.
- What a task has cost: Sol, a 130-line tool with tests, 0.7 million tokens and about 4% of ChatGPT's 5-hour quota; Astra high, one engine change, 14.5 million and about 40%. Start with Sol.
- Prefer ChatGPT when both can do it. See its quota with `py remaster-tools/delegate.py quota`. When it runs out, use Claude or wait; do not buy more.
- One writer per file at a time. Independent tasks may run at the same time, but **at most two Astra tasks at once**: start the next when one ends. If the 5-hour quota runs out with many open, none may have a result.
- **What may go to OpenAI:** this repository, text written for the task and, since the user allowed it on 25 December 2026, captures and models of the original game and the art made from them. Send only the files the task needs, with `--with`. Never the game's own data files, the player's saves or the user's details. The permission covers these agents only: nothing made from the game is committed or published.

### Briefs and reviews

- A brief says what to change and why, the files and functions to start from, what must not change, how to know it is done, and what to report. Under 60 lines. Give the findings, not the story.
- The agent's report is not proof. The director reads the whole diff and runs the checks. For a picture, look at it in the game beside 1997.
- If it fails, send it back once with the exact failure (`resume`, `SendMessage`). If it fails again, the director fixes it or gives it to the next role up. No third round.

## Spend less, keep the quality

What costs is the context read again on every call. One day's session of this project made 487 calls with 246,000 tokens of context on average, and that was most of its cost.

- **One task, one session.** Once a task is pushed and the context is over about 100,000 tokens, tell the user it is a good moment to start a new session, and give them the first message for it. The journal carries the rest.
- **Few calls.** Put commands that do not need each other's result into one call. Decide, then act.
- **Short output.** Send builds, tests, bakes and logs to a file and print the result and the errors. Aim for under 100 lines. Never print a whole log, pack or JSON dump.
- **Read parts.** Search first, then read the function. Do not read again what you have just written.
- **Few pictures.** One contact sheet, cropped to what matters and at most 1600 pixels wide, instead of many captures. Look again only after a change that shows.
- **Quick drafts.** Bake a crop with few samples until the shape is right, then one final bake.
- **Reuse.** `play.py` runs a console script in every mode, compares the states and makes the sheet. Do not write a new test script for that.
- **Do not poll.** Run long jobs in the background and wait for the notice.

These never get cut: state equal to 1997, HD off pixel-identical, `review.py --replay --self-test` and the host tests after an engine change, and a look at the result in the game. Run the full set once, before the commit; while working, run only what the change touches.

## Records and limits

- Before a task append a dated start entry to the journal with its ID and scope. Before handing off record: status, changes, exact checks and evidence paths, what was not tested, rollback and the next TODO. Under 15 lines. Keep earlier entries as they are; when the journal passes 12 KB, move the oldest whole to the archive.
- Tick a plan checkbox only after verification, and move the finished card whole to [the finished plan](lba2-classic-community/docs/plan/remaster-plan-done.md). Keep the plan under 12 KB.
- Keep the original launcher, build and player saves intact. Use isolated profiles for tests.
- The game's data is read-only. Anything made from it stays in `remaster-work`, which git ignores.
- Commit and push each finished task to `origin`, with the GitHub noreply address. Never to the engine's upstream.
- Ask before downloading anything new.
