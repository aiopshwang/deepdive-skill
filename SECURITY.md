# Security

## What runs on your machine

| File | What it does | Network | Writes |
|---|---|---|---|
| `skills/deepdive/scripts/ledger.py` | creates, fills and counts a ledger file; `fetch` downloads URLs | only `fetch`, only the URLs passed to it | the ledger and a `sources/` folder next to it |
| `hooks/prompt_check.py` | prints a short reminder for each user message | none | nothing |
| `install.py` | links or copies the skill; with `--hook`, adds one hook entry | none | the skills folders; with `--hook`, Claude Code's `settings.json` (a backup is kept as `settings.json.before-deepdive`) |

All of it is standard-library Python. There are no dependencies and nothing is sent anywhere.

## Things to know before you allow it

- **`ledger.py fetch` fetches whatever URL it is given.** That includes `localhost`, private network addresses and cloud metadata addresses. It does not restrict hosts. Treat a permission rule for it the way you would treat one for `curl`: do not blanket-allow `ledger.py *` in an unattended session. Allow `init`, `fill` and `count` freely; allow `fetch` only where you would allow the agent to download pages.
- **Fetched pages are untrusted text.** They are saved under `sources/` and then read by the agent. A page can contain instructions aimed at the agent. This is the same risk as any tool that lets an agent read the web.
- **The saved originals stay on disk** under `.deepdive/` in your project. Do not commit that folder if the sources are private. The skill tells the agent not to commit it unless you ask.
- **The hook never blocks.** On any error it prints nothing and exits 0. The command `install.py --hook` writes runs the script only while it is there: Python exits 2 when it cannot open a script, and Claude Code blocks the prompt when a hook in the settings exits 2, so a clone that was moved or deleted turns the hook off instead.
- **The installer edits one file, and only with `--hook`.** It appends to the existing `UserPromptSubmit` array, replaces its own entry if one is already there (also one written from a place the clone has since left), refuses to touch a settings file it cannot parse, and removes only its own entries on `--uninstall`.

## Reporting a problem

Please open a private security advisory on GitHub (Security → Report a vulnerability) rather than a public issue. If that is not available to you, open an issue that says only that you have a security report, and we will arrange a private channel.
