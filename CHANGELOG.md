# Changelog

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
