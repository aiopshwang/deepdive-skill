---
name: deepdive
description: "Do the work several levels deeper instead of skimming, and leave receipts. Use BEFORE starting any task that needs research or works from provided materials (links, sites, files, folders, logs), adopts or judges by a named concept, method, standard or tool, asks for a review, comparison or root-cause judgment, carries quality words such as 'properly', 'thoroughly' or 'carefully', or produces a design or structure that later work builds on - even when the request sounds casual. Lists every source up front, records what was actually looked at in a ledger with verbatim evidence, has the quotes machine-checked against the saved originals, gets a second pair of eyes, and reports by the counted numbers."
license: MIT
compatibility: Needs python3 (3.9 or later) to run the bundled ledger tool. Saving web originals needs network access.
metadata:
  version: "0.1.0"
  homepage: https://github.com/aiopshwang/deepdive-skill
---

# deepdive

A procedure for doing a task so that the person who asked can look closely at the result and find nothing to send back.

## Why this exists

Shallow work follows the same four moves. They show up again and again in real transcripts.

1. The answer is decided before the material is looked at. Sources and concepts are then used only as labels on that answer.
2. The request is read in its cheapest sense, and nobody checks.
3. The hard core is pushed to "later" and never comes back.
4. The report uses stronger words than the work supports.

The requester cannot see the process. They notice only after digging into the result, and then they have to ask a second time. A promise to "go deeper" does not stop these four moves. So this procedure asks for no attitude. It makes you leave **things someone else can count**: list what you will look at before you look, write down what you actually saw with evidence, and take the numbers in your report from that record. Shallow spots then show up as blanks and numbers before anyone has to go looking for them.

## 0. Depth check — on every user message, before working

Before the first tool call, look for five signals.

| Signal | Meaning | Example |
|---|---|---|
| Material | you must find sources, or you are given some to work from | links, files, folders or logs with "summarize these twelve papers" |
| Concept | a named concept, method, standard or tool is being adopted, or used to judge | "what if we made this a state machine?" |
| Judgment | a review, a comparison, or finding a cause | "is this design OK?" · "find out why it is slow" |
| Quality words | properly, thoroughly, carefully, efficiently and the like | "look into this properly" |
| Foundation | later work will be built on the result | a design, a structure, a standard, a framework |

Write the outcome as the first line of your reply. Always. If the line is missing, the user knows at once that the check was skipped.

- A signal is present: `Depth check: 12 sources · quality word "properly" → going deep`
- The message continues the previous task: `Depth check: continuing the previous task (deep)`
- None: `Depth check: n/a` — then work as usual.

Turn it on for casual requests too. Big tasks often start as one-line questions. When in doubt, count the signal as present.

**Language.** Work in the user's language: the depth-check line, the plan and the report are written in it. The ledger tool speaks English and Korean; `ledger.py init <name> --lang ko` creates a Korean ledger, and the tool answers in the language of the ledger. For any other language, keep the English keywords and write the free text in the user's language.

## 1. Pick the size

| Size | When | What you leave | Who checks |
|---|---|---|---|
| Light | three sources or fewer, and no Concept or Foundation signal | the plan and what you saw, in a few lines inside the reply | you |
| Deep | everything else | a ledger file | a fresh agent that has not seen this conversation |
| Deepest | a Foundation signal, or the decision to adopt a new concept or method | a ledger file | a different tool (Claude ↔ Codex) |

Light still means steps 2 to 6. You write them in the reply instead of in a ledger file.

## 2. Plan, and show the plan

Create the ledger (not for Light): `python3 <this skill's folder>/scripts/ledger.py init <short task name>`. Then show the user the plan in eight lines or fewer.

1. **The request, verbatim.** Copy the user's words. Tidying them narrows the meaning.
2. **Strong reading vs cheap reading.** For each word in the request, quality words and concept names above all, put the reading that means the most work next to the one that means the least, and choose the strong one. Example: the strong reading of "use these as reference" is "go through them to the end and actually use what is in them"; the cheap reading is "glance at them and make up something similar".
3. **Count what you will look at.** If nothing was given and you have to find sources, find them first and list them. Unfold what you were given into single items: a site into sections and pages, a folder into files, a long document into chapters. Give each item a depth.
   - `skim` — the listing, the title, the first screen.
   - `read` — the body or the real screen, from start to end.
   - `dissect` — the inside: read the source code or the raw data, or run it.
   - If a tool hands you a summary or an excerpt instead of the original (search results, fetch tools that summarize a page), that is a `skim`. `read` and `dissect` mean you got the original itself: the page, the file, the code.
   - Save every original you can (web pages, documents): `ledger.py fetch <ledger> <url …>`. It saves many at once into `sources/` next to the ledger and adds the lines under Sources. It also lists the links on those pages that are not in the ledger yet. When you unfold a site, pick from that list and fetch on. A text that continues over several pages is one source, up to its last page.
   - If the way to the originals is blocked (sandbox, permissions), say so in the plan. As things stand, those sources stay at `skim`. Opening the way is the user's decision.

   If there is too much to look at deeply, write down, **before looking**, the rule you will use to pick what gets the deep look. Skim everything, then pick by that rule. If the task is a judgment, include sources that could overturn your first idea.
4. **Done when.** State what must be true for the task to be finished, in words someone else can check.
5. **Deferred and dropped.** Write them down; do not hide them. The core of the request, the very thing the user's words point at, is not deferred without asking. Do not use a later stage's worry as an earlier stage's filter.
6. **Expected time, and the hands you will use** (subagents, other tools).

Show the plan and start right away. Stop to ask in only two cases, and ask with short options.

- The estimate is over an hour.
- The request reads two ways about *what is wanted*, and the amount of work differs a lot between them.

## 3. Decide after looking

- Before looking, write two or three lines under "Before looking" in the ledger: what you would deliver if you had to answer right now.
- After looking at everything, write "What changed after looking". Looking properly always turns up something you could not have known beforehand. If nothing changed, you have not looked enough. Go back and look more.
- Decide the direction, the categories and the frame of the result only after you have looked at everything.
- When sources disagree, do not walk past it. Find and read whatever settles which one holds now: dates, versions, later corrections, deprecation notices. Record both statements, the side you followed and why under "Conflicts" in the ledger, and say it in the result as well. If you cannot settle it, put both in the report. For a source that exists in several versions, note on its line which version you looked at.

## 4. Keep the ledger

Fill one line for each thing you look at. The line format is in the comments of the ledger template; the full format and a worked example are in [the ledger format](references/ledger.md). The tool does the legwork.

1. `ledger.py fetch <ledger> <url …>` — saves originals into `sources/` and adds the lines.
2. Read the texts in `sources/`. Do not fetch again what you already saved.
3. `ledger.py fill <ledger>` — pass `id | depth | evidence | got` lines all at once; it fills the lines and counts right away.
4. Write the roots, the conflicts and what you deferred, then count again with `ledger.py count <ledger>`.

- **Evidence is something you can only know by opening the thing.** "Opened it" and "confirmed" are not evidence. Write what someone else can re-open and compare: a file name and line numbers, a value measured on the screen, a sentence copied out. Evidence with neither a quote nor a number is flagged by the tool.
- **Lines with an original are checked by the tool.** A file on this machine named in `what` is its own original; a saved page is named in `original`. Copy sentences from the original verbatim, in quotes. A sentence that is not in the original is flagged. To mark a line `read` or `dissect`, one quote must come from the back half of the original; if you did not read to the end, mark it `skim`. A URL marked as read with no saved original is flagged too, and so is a path in `what` with no file behind it. For things that cannot be saved, such as something you can only see on a screen, write `original: none(reason)`.
- What you could not see, record as not seen and say why. What you saw less deeply than planned, record as it was.
- For each major part of the result, write its root: which ledger lines it came from. A part that did not come from the sources is marked `mine`. Writing something of your own is not the fault. Making it look as if it came from the sources is.
- A part built only on skims was built on the surface. The tool flags it. Look deeper, or say so in the report.
- Do not count by hand. `ledger.py count <ledger>` counts.

## 5. Verify

Before finishing, run `ledger.py count`. Fix what it flags (empty evidence, a sentence that is not in the original, quotes only from the front, lines not looked at yet, parts built on skims), or carry it into the report as not done.

Deep and Deepest get a second pair of eyes, because what you missed is not on your own checklist. How to call one, and the brief to hand over, are in [second pair of eyes](references/verify.md). The outline:

- Give the verifier only the request (verbatim), the ledger and the result. Not your explanation, and not your excuses.
- The verifier picks ledger lines, re-opens the real thing and compares, and looks for what the requester would point at on a close look. It does not re-check quotes the tool already matched against the original. It checks what the tool cannot see: whether what was read was carried over correctly, and whether the result fits the request.
- Fix what it finds. What you cannot fix goes into the report as it is. Nothing is passed over quietly.
- If the project's rules require asking before using subagents or other tools, ask first.
- If the tool for the required verifier is not available, go one level down and say so in the report.

## 6. Report

1. The conclusion first.
2. Then the count line. Copy the line that `ledger.py count` printed, as it is.
3. Then what was not done, what was deferred, and what is your own.
4. Then one or two lines on who verified and what they found.

Do not use words stronger than the ledger. "Confirmed", "all" and "based on" are for when the ledger backs them. Do not write as if you saw something that is not in the ledger.

## When adopting a concept or a method

With a Concept signal, add four things to the procedure above. A concept is easy to borrow by name without its substance.

1. **Read the primary source before answering.** Open at least one place that defines the concept (the standard, the official documentation, the original paper) and at least one that uses it in practice. Memory is not a source. Only what you opened this time goes into the ledger.
2. **Write the conditions for the real thing.** "What it must have to be called X": three to seven lines, each with where you read it. A condition must be something you can check in the result.
3. **Ask whether it is the right choice, and explain it so the user can judge.** Say what it solves in this task, what it does not, a lighter alternative, and what it costs, in terms of the user's own case. If it does not fit, say so. Asking a user who only knows the name "is this the X you had in mind?" is not a check. Build only once the user is able to judge for themselves.
4. **At the end, go through the conditions.** Record in the ledger which part of the result meets each one. If a condition is not met, do not call the result "X-based". Say what is missing.

## When the user says the work was shallow

Before redoing the task, append one line to `.deepdive/field-log.md` in the working folder, and show the user that line. These lines are the raw material for improving this skill. Start the line with the date, with no list marker and no table pipe in front, because the tool that collects these lines reads lines that start with a date.

`date (2026-01-31) | tool (Claude Code · Codex) | the request, verbatim | what was shallow | which step was skipped (check · plan · look · ledger · verify · report) | the depth-check line at the time`

Then go through this procedure again from the top.

## The project's rules come first

If the project's rules (CLAUDE.md, AGENTS.md) are stricter, follow them. If they require asking before using subagents or other tools, ask. If they say where working files go, put the ledger there. If they do not, the ledger goes under `.deepdive/` in the working folder, and it is not committed unless the user asks.
