<p align="center">
  <img src="assets/banner.svg" alt="deepdive: your agent says it read the docs. Make it show the receipts." width="100%">
</p>

<p align="center">
  <b>English</b> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/aiopshwang/deepdive-skill/actions/workflows/tests.yml"><img src="https://github.com/aiopshwang/deepdive-skill/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20·%20stdlib%20only-3776ab" alt="Python 3.9+, standard library only">
  <img src="https://img.shields.io/badge/Claude%20Code-plugin%20%2B%20skill-d97757" alt="Claude Code plugin and skill">
  <img src="https://img.shields.io/badge/Codex-plugin%20%2B%20skill-111111" alt="Codex plugin and skill">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
</p>

# deepdive — the anti-skim skill for Claude Code and Codex

**Your agent says it "read the docs". deepdive makes it show the receipts.**

deepdive is an [Agent Skill](https://agentskills.io) for Claude Code and OpenAI Codex. It stops an AI coding agent from skimming, and it makes "I read it" something you can check: every source is listed before the work starts, every claim is tied to a sentence the agent copied out, and a small script checks those sentences against the saved originals.

```text
Ledger: 48 sources — 18 dissected · 30 read · 0 skimmed · 0 missed · 0 pending
      | checked against originals: 48 lines — 106 of 106 quotes found · quoted from the back half 48 / 48
      | conditions 7 of 7 met | conflicts 9 | my own parts 1 / 14 | deferred 3
```

That line is not written by the agent. `ledger.py` counts it from the agent's ledger, and the agent pastes it into its report as it is. (Real numbers: the ledger from [our benchmark run](bench/results/RESULTS.md), counted with the current tool and shown here with English labels. In real output it is one line.)

## The problem

Agents look like they think hard about what you give them. Often they don't.

- You hand over twenty reference links. Three get used.
- You ask for work "based on" a method or a standard. You get the name and the vibe.
- The report says "reviewed the documentation". It reviewed the first screen.

You find out only after digging into the result, and then you ask a second time. The second answer is the good one. **deepdive is for the second ask you should not have to make.**

Telling an agent to "be thorough" does not fix this, because the shallow path is always the same four moves: decide the answer before looking, read the request in its cheapest sense, push the hard part to "later", and report in stronger words than the work supports. deepdive does not ask for an attitude. It makes the agent leave things someone else can count.

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="How deepdive works: depth check, plan, look, ledger, verify, report" width="100%">
</p>

| Step | What the agent does | What you see |
|---|---|---|
| **0. Depth check** | On every message, before working, looks for five signals: material, a named concept, a judgment, quality words, a foundation for later work | One line at the top of every reply: `Depth check: 12 sources · quality word "properly" → going deep`, or `Depth check: n/a` |
| **1–2. Plan** | Copies your request verbatim, picks the *strong* reading over the cheap one, lists every source it will look at and how deeply, says what "done" means | A plan of eight lines or fewer. It then starts; it stops to ask only if the job is over an hour or your request reads two ways |
| **3. Look** | Saves the originals (`ledger.py fetch`), reads them, and only then decides the shape of the result. Where sources disagree, finds out which one holds now | A "conflicts" table: what was stale, what it followed, and why |
| **4. Ledger** | One line per source: what it looked at, how deeply, and a sentence copied verbatim. Each part of the result gets a root, or is marked as its own | A file you can open: `.deepdive/<date>-<task>/ledger.md` plus the saved originals |
| **5. Verify** | Runs `ledger.py count`. For bigger work, hands the request, the ledger and the result to a second pair of eyes that did not see the process | Anything flagged is fixed, or carried into the report as not done |
| **6. Report** | Conclusion first, then the count line as printed, then what was not done, what was deferred, and what is its own | No "confirmed" or "all" unless the ledger backs it |

### What the script checks, and what it does not

`ledger.py count` flags, mechanically:

- a source that was listed and never looked at
- evidence with nothing to re-open (no quote, no number)
- a quoted sentence that is **not in the saved original**
- a source marked `read` whose quotes all come from the **front half**
- a URL marked `read` with no saved original
- a part of the result built only on sources that were skimmed
- a disagreement between sources with no side taken

It does **not** prove the agent understood what it read. A quote from the back half shows the agent got there, and a read receipt shows a message was opened. Neither shows it was understood. Whether the quotes were read correctly is the job of the second pair of eyes, and of you.

## Install

Pick one way. Then check that it is on (below).

### Claude Code — as a plugin (skill + hook)

```
/plugin install deepdive --marketplace aiopshwang/deepdive-skill
```

One line, on Claude Code 2.1.275 or later. On older versions: `/plugin marketplace add aiopshwang/deepdive-skill`, then `/plugin install deepdive@deepdive-skill`.

The plugin brings the skill and a `UserPromptSubmit` hook that asks for the depth check on every message. Claude Code's own estimate for it is about 180 tokens always in context and about 3.2k tokens when the skill fires (`claude plugin details`).

### Codex — as a plugin

```
codex plugin marketplace add aiopshwang/deepdive-skill
codex plugin add deepdive@deepdive-skill
```

Codex gets no hook here. To turn the depth check on for every request, paste [`always-on.md`](always-on.md) into `~/.codex/AGENTS.md`.

### Either tool — with the installer

```
git clone https://github.com/aiopshwang/deepdive-skill
python3 deepdive-skill/install.py --hook
```

It links the skill into `~/.claude/skills` and `~/.codex/skills`, adds the hook to Claude Code's settings (keeping a backup, and leaving your other hooks alone), and never edits `CLAUDE.md` or `AGENTS.md`. `--dry-run` shows what it would do, `--project <dir>` installs into one project, `--uninstall` removes exactly what it added. If you move or delete the clone, the hook turns itself off rather than failing every prompt; run `install.py --hook` again from the new place to move the links and the hook there.

### Korean edition · 한국어판

The skill ships in two editions with the same procedure and the same tool. For Korean: `/plugin install deepdive-ko --marketplace aiopshwang/deepdive-skill`, or `python3 install.py --lang ko --hook`. See [README.ko.md](README.ko.md).

### Check that it is on

Open a new session and ask for anything. **The first line of the reply should be `Depth check: …`.** This is the check that counts, whichever way you installed. If the line is not there, the skill is not on in that session.

To see what is installed:

- **Plugin:** `claude plugin list` (Claude Code) or `codex plugin list` (Codex) should show `deepdive@deepdive-skill` as enabled.
- **Installer:** `python3 deepdive-skill/install.py --check` shows, for each tool, whether the skill and the hook are in place and whether the skill is on for every request. It also recognises the plugin installs above, warns if the skill is installed twice (folder and plugin), and says which edition is installed.

## Use

Just work. There is nothing to invoke.

| You say | First line of the reply |
|---|---|
| "Summarize these twelve papers properly." | `Depth check: 12 sources · quality word "properly" → going deep` |
| "Is this schema design OK?" | `Depth check: judgment · foundation → going deep` |
| "What if we made this a state machine?" | `Depth check: concept → going deep` |
| "Rename this variable." | `Depth check: n/a` |

When a named concept is involved, deepdive adds four things: read a primary source before answering, write down the conditions for "the real thing", explain the choice so that you can judge it, and at the end go through those conditions against the result. If one is not met, the result is not called "X-based".

If the result is still shallow, say so. The agent appends one line to `.deepdive/field-log.md` in your project (what was asked, what was shallow, which step was skipped) and starts the procedure over. Those lines are what the skill gets tuned on. If you are willing, [open an issue](https://github.com/aiopshwang/deepdive-skill/issues) with them.

## The ledger tool

One file, standard library only, Python 3.9+. It speaks English and Korean.

```
ledger.py init <task name>            create .deepdive/<date>-<task>/ledger.md
ledger.py fetch <ledger> <url …>      save originals into sources/ and add a line for each; lists same-site links not yet in the ledger
ledger.py fill <ledger>               fill many lines at once from "id | depth | evidence | got" lines, then count
ledger.py count <ledger>              print the count line and everything that is flagged
```

```text
$ ledger.py fetch ledger.md https://docs.example/guide https://docs.example/missing
S01  saved  3,823 chars  sources/S01.txt  — Guide
S02  failed: HTTP 404 — https://docs.example/missing
saved 1 · failed 1 · already there 0
2 same-site links on the saved pages are not in the ledger yet (list: sources/links.txt):
  https://docs.example/install
  https://docs.example/faq

$ ledger.py fill ledger.md <<'NOTES'
S01 | read | "A sentence copied from the front of the page." | what I took from it
NOTES
Filled 1 line
Ledger: 2 sources — 0 dissected · 1 read · 0 skimmed · 0 missed · 1 pending | checked against originals: 1 line — 1 of 1 quotes found · quoted from the back half 0 / 1 | deferred 0
Flagged 3:
- S01: every quote is from the front of the original (the furthest ends at 1%). If you read to the end, add one from the back half; if not, change `done` to skim
- S02: not looked at yet. Look at it, or change it to [!] and say why
- No lines under Roots. For each major part of the result, say which lines it came from
```

This is real output against a local test page; the host name is changed and two hint lines are cut. The format is described in [references/ledger.md](skills/deepdive/references/ledger.md).

## Does it work? What we measured

We built a [benchmark](bench/README.md): a made-up 48-page documentation site on localhost, with stale values on the early pages and the corrections buried on later ones, and a server that logs every page fetched. One request, three runs, each requested as Opus 5.5 at xhigh effort (the harness does not report which model actually ran).

| | no skill | deepdive v0.1 |
|---|---|---|
| pages fetched | 48 / 48 | 48 / 48 |
| planted facts correct | 13 / 14 | 13 / 14 |
| time | 4 min 32 s | 9 min 36 s |
| tokens | 79,704 | 142,436 |
| quotes checked against the originals | none | 106 of 106, by the tool |
| disagreements between sources written down | in the answer | in the answer and in the ledger (9) |

**The plain reading: when the originals were within reach, this model read everything by itself. deepdive did not make the answer more correct. It made the answer checkable, and it cost about twice the time.**

Where we saw a difference was the opposite case. In an earlier probe, a web research question was run in a sandbox that blocked the source sites. The run without the skill answered from search summaries and never said it had read no original. The run with the skill opened by saying so: 19 sources, none read in the original. That was one run each, so take it as an observation, not a result.

Everything behind the table is in the repository: [the three answers, the ledger with its 48 saved originals, the server logs and the per-fact grading](bench/results/RESULTS.md). The write-up also lists what a review caught in our own first report.

### When it is worth it

- **Use it** when being wrong is expensive, when later work will be built on the result, when you need to know what was actually read, or when you will hand the result to someone who will check.
- **Skip it** for quick questions and small edits. It stays out of the way there: one line, `Depth check: n/a`.

## Status: what is verified and what is not

This is v0.1.0, an early release. In the spirit of the skill:

| Verified | Not verified yet |
|---|---|
| 186 unit tests (tool, installer, hook, benchmark tools) pass on Python 3.9, 3.11, 3.13 and 3.14. A few create files named `CLAUDE.md`, `AGENTS.md`, `.claude`, `.agents` and skip themselves in a sandbox that forbids those names | A plugin install from GitHub in a live Claude Code session |
| `claude plugin validate` passes for the marketplace and both plugins (Claude Code 2.1.325) | Any live Codex session |
| Codex CLI 0.153.4 adds the marketplace and installs the plugin (tested with a scratch `CODEX_HOME`) | `npx skills add aiopshwang/deepdive-skill` (the layout follows the convention; we have not run it) |
| The installer and the hook, against scratch config folders; the hook `install.py --hook` adds, in live `claude -p` sessions (Claude Code 2.1.325) | The plugin's hook firing in a live session |
| The benchmark above: three runs, with the skill's text put into the request | Whether an installed skill fires as reliably as the injected text; variance; other models |
| The English edition is a translation of the Korean one, held to it by tests | A benchmark run of the English edition (the runs above used the Korean edition) |

If you try it and the first line is not there, or the agent still skims, that is exactly what we want to hear about.

## FAQ

**How do I stop Claude Code or Codex from skimming files, docs or links?**
Make skimming visible instead of asking for effort. deepdive has the agent list every source before it looks, record what it looked at with a copied sentence, and let a script check the sentences against the saved originals. A source that was only skimmed shows up as `skimmed` in the count.

**Does it make the answers more accurate?**
Not in our benchmark: 13 of 14 with and without. In our runs the model read everything it could reach, with or without the skill. What changes is that you can check what was read, and that an agent that could not read the originals has to say so.

**How much does it cost?**
In our run, about 1.8 times the tokens and 2.1 times the time of the same task without it. Most of that is the ledger, which was longer than the answer. On requests with no signal the cost is one line.

**Is this a "deep research" agent?**
No. It does not search for you or orchestrate subagents. It is a procedure and a checker that sit on top of whatever your agent already does, including its own research tools.

**Does the tool send my data anywhere?**
No. `ledger.py` is one standard-library Python file. `fetch` downloads the URLs the agent passes to it and writes them next to the ledger. It will fetch any URL it is given, including localhost and intranet addresses, so allow it the way you would allow `curl`. See [SECURITY.md](SECURITY.md).

**Why is there a Korean edition?**
The skill was written in Korean first, against real transcripts of shallow work, and benchmarked in Korean. The English edition is a full translation. The ledger tool reads and writes both.

**Does it work with other agents?**
The skill follows the open Agent Skills format (`SKILL.md` plus a script), so tools that load such skills should be able to use it. We have only tested Claude Code and the Codex CLI.

## What is in the repository

| Path | What |
|---|---|
| [`skills/deepdive/`](skills/deepdive/) | The skill, English edition: `SKILL.md`, the ledger format, the verifier brief, `scripts/ledger.py` |
| [`ko/`](ko/) | The Korean edition, as its own plugin |
| [`hooks/`](hooks/) | The per-request hook (answers in the language of the message) |
| [`always-on.md`](always-on.md) · [`always-on.ko.md`](always-on.ko.md) | The text to paste into `CLAUDE.md` / `AGENTS.md` instead of, or as well as, the hook |
| [`install.py`](install.py) | Installer, uninstaller and `--check` |
| [`bench/`](bench/) | The benchmark site, its tools, and the results of our runs |
| [`evals/`](evals/) | An eval case in `claude plugin eval` format (Korean meeting notes) |
| [`tests/`](tests/) | `python3 -m unittest discover -s tests` |

## Contributing

Issues and pull requests are welcome, most of all reports of where it still skimmed. See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
