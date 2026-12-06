# Changelog

## 0.1.0 — 2026-12-06

First public release.

- The procedure: depth check on every request, plan with the strong reading, sources listed before looking, a ledger with verbatim evidence, roots for each part of the result, conflicts between sources, a second pair of eyes, and a report that carries the counted line.
- `ledger.py`: `init`, `fetch` (saves originals and adds the lines), `fill` (fills many lines at once), `count` (checks quotes against the saved originals, asks for a quote from the back half of anything marked as read, and counts what was too short to ask).
- Two editions, English and Korean, with one tool that reads and writes both vocabularies.
- A `UserPromptSubmit` hook for Claude Code that answers in the language of the message.
- Packaged as a plugin marketplace for Claude Code and Codex, and installable with `install.py`.
- A benchmark (a made-up 48-page site on localhost that logs what is fetched) and the records of three runs.

Known gaps are listed under "Status" in the README.
