# Changelog

## 0.2.1 — 2026-12-08

- **Work modelled on references opens the inside of the ones it uses**: the page source, stylesheets and scripts of a web page, the code of a repository, the raw data of a document. What is inside is actually used, a value picked by eye from the surface counts as the worker's own, and a reference whose inside was not opened is listed under "not seen". Why: in a replay of a recorded incident, a request to make something with references took colours and fonts by eye from pictures and never opened the references' source, although it was within reach. That was the correction the requester had to make at the time, and 0.2.0 did not prevent it. After the change, a rerun downloaded the stylesheets and scripts of the references it chose and took its values from them (one run). A blind scorer still counted this as only partly done: values were taken, layouts and components were not, and the references were seen only as thumbnails.
- **Deep and Deepest work is not finished without the second pair of eyes.** It is called before the report is written. Only when it cannot be (no tool for it, or the project's rules make you ask first) does the report say why. Why: in the 0.2.0 eval runs the fresh reviewer ran in 3 of 5 deep cases, although the skill was read in all 5. With 0.2.1 it ran in 4 of 5, and the skill arm took 2.3 to 3.7 times the time of the no-skill arm on three cases (0.2.0: 1.5 to 2.8; one run each).
- **The size is defined where it is chosen.** The hook and the always-on text say what light is (three things to look at or fewer, no Concept or Foundation signal) next to the choice, and a job whose count is not known yet starts as deep. Why: the first live runs of the English edition called a six-file job and a ten-file job light, so they skipped the skill and the reviewer. After the change both were sized deep, read the skill and used a fresh reviewer, which caught an overstatement and two ambiguities (one run each).
- Evals: the plan-before-first-tool indicator also accepts a plan written on the depth-check line itself, after its arrow.

## 0.2.0 — 2026-12-08

The procedure is lighter, and its core rules now reach every message. Why: on our new eval cases the 0.1.1 skill took 3.7 to 6.2 times the time of the same case without it while the outcome checks came out about the same, and its plan was never shown before work started (0 of 6 runs). In a replay of a recorded incident, a three-sentence reminder alone (open the defining source and a place of use, memory is not a source, write the conditions with where they were read, say what could not be opened) already opened the defining sources the original answer never had. Two outside reviews (other vendors' models) read the evidence and the draft before anything changed. What was measured, and how little, is under "Does it work?" in the README.

- **The hook and the always-on text carry the behaviour itself**, not only "read the skill": before the first tool call, a `Depth check:` line naming the signals and the size (light · deep · deepest), then two or three lines on what will be opened and handed back; open the real thing, not a summary; memory is not a source; for a concept, open where it is defined and where it is used, and write its conditions with where they were read; end with what was seen · not seen · made up. For deep and deepest work it says to read the skill, where the second pair of eyes and the ledger are.
- **A message that settles an earlier choice** ("let's go with that") inherits that choice's signals; an earlier answer nobody checked is not evidence.
- **The ledger is for the largest jobs**: deepest work (a foundation, or a decision to adopt a concept), ten or more things that each need a full look, a user who asks for the record, or a handoff to another agent or session. Other work ends with three receipt lines in the reply (seen · not seen · mine) and, for deep work, where each supporting point was read.
- **The plan is two or three lines** under the depth-check line, before any tool call, instead of eight lines that came, if at all, after the work.
- **Dropped forced rules**: "if nothing changed after looking, you did not look enough", "always choose the strong reading", "decide nothing before everything is seen", and the three-to-seven quota of conditions. The tool still asks for a quote from the back half of anything marked `read`; the skill no longer calls that proof of understanding.
- **The verifier brief** works with or without a ledger and hunts defects: missing requirements, the three to five claims the conclusion turns on (re-opened, including claims with no source), the concept's conditions applied to the result, words stronger than the work, and what the requester would push back on. Both editions hand over the same steps. `verify.md` says how to name another model when a tool refuses its default one (`-m` for Codex, `--model` for Claude Code).
- Evals (`evals/`): seven cases in Korean, two of them held out until the final check; skill-only indicators for the plan before the first tool call and the receipt at the end.
- **If you pasted the always-on text** into `CLAUDE.md` or `AGENTS.md` (the way to turn it on for every request in Codex), paste the new `always-on.md` or `always-on.ko.md` over the old one. `install.py --check` looks only for the heading, so it does not notice old text.

## 0.1.1 — 2026-12-07

- `ledger.py count`: a file on this machine named in `what` is held to the same rules as a saved original, as the docs already said. A line marked `read` or `dissect` needs a verbatim quote from it, and one from the back half. A path to a file in `what` (a folder and a file name) with nothing behind it is flagged instead of skipped.
- `install.py --hook`: the hook command runs the script only while it is there. Before, moving or deleting the clone blocked every prompt: Python exits 2 when it cannot open a script, and Claude Code blocks the prompt when a hook in the settings exits 2. Running `install.py --hook` again from the new place now replaces the old hook and the old skill links instead of leaving them, `--uninstall` removes them, and `--check` names a hook that runs a file that is gone, also where something else turns the skill on. A hook added by 0.1.0 keeps its old form until `install.py --hook` runs again; `--check` points it out. Running `--hook` with the other `--lang` now switches the hook's language too.

## 0.1.0 — 2026-12-06

First public release.

- The procedure: depth check on every request, plan with the strong reading, sources listed before looking, a ledger with verbatim evidence, roots for each part of the result, conflicts between sources, a second pair of eyes, and a report that carries the counted line.
- `ledger.py`: `init`, `fetch` (saves originals and adds the lines), `fill` (fills many lines at once), `count` (checks quotes against the saved originals, asks for a quote from the back half of anything marked as read, and counts what was too short to ask).
- Two editions, English and Korean, with one tool that reads and writes both vocabularies.
- A `UserPromptSubmit` hook for Claude Code that answers in the language of the message.
- Packaged as a plugin marketplace for Claude Code and Codex, and installable with `install.py`.
- A benchmark (a made-up 48-page site on localhost that logs what is fetched) and the records of three runs.

Known gaps are listed under "Status" in the README.
