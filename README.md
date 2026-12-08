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

deepdive is an [Agent Skill](https://agentskills.io) for Claude Code and OpenAI Codex. It pushes an AI coding agent to open the real thing instead of skimming, and it makes "I read it" something you can check: the agent says what it will open before it starts, ties each conclusion to where it was read, and ends with what it saw, what it did not see, and what it made up. On the largest jobs it keeps a ledger, and a small script checks the copied sentences against the saved originals.

```text
Ledger: 48 sources — 18 dissected · 30 read · 0 skimmed · 0 missed · 0 pending
      | checked against originals: 48 lines — 106 of 106 quotes found · quoted from the back half 48 / 48
      | conditions 7 of 7 met | conflicts 9 | my own parts 1 / 14 | deferred 3
```

That line comes from a ledger, kept on the largest jobs. It is not written by the agent: `ledger.py` counts it from the ledger, and the agent pastes it into its report as it is. Everyday work ends with three plain receipt lines instead. (Real numbers: the ledger from [our benchmark run](bench/results/RESULTS.md), counted with the current tool and shown here with English labels. In real output it is one line.)

## The problem

Agents look like they think hard about what you give them. Often they don't.

- You hand over twenty reference links. Three get used.
- You ask for work "based on" a method or a standard. You get the name and the vibe.
- The report says "reviewed the documentation". It reviewed the first screen.

You find out only after digging into the result, and then you ask a second time. The second answer is the good one. **deepdive is for the second ask you should not have to make.**

Telling an agent to "be thorough" does not fix this, because the shallow path is always the same four moves: decide the answer before looking, read the request in its cheapest sense, push the hard part to "later", and report in stronger words than the work supports. deepdive does not ask for an attitude. It makes the agent leave things someone else can re-open and compare.

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="How deepdive works: depth check, say it, look, where from, verify, report" width="100%">
</p>

| Step | What the agent does | What you see |
|---|---|---|
| **0. Depth check** | On every message, before the first tool call, looks for five signals: material, a named concept, a judgment, quality words, a foundation for later work, and picks a size: light, deep or deepest | One line at the top of every reply: `Depth check: 12 sources · quality word "properly" → deep`, or `Depth check: n/a` |
| **1–2. Say it** | Right under that line, before working: what it will open and how deeply, what it will hand back, what it leaves out | Two or three lines. It then starts; it stops to ask only if the job is over an hour or your request reads two ways |
| **3. Look** | Opens the real thing (the original, the file, the code, the actual screen), not a summary; memory is not a source. Where sources disagree, finds out which one holds now | Which side it followed, and why |
| **4. Where from** | Ties each supporting point to where it was read (file and line, page and section, a copied sentence) and marks its own parts as its own. On the largest jobs, a ledger file with the saved originals | Places you can re-open and compare; `.deepdive/<date>-<task>/ledger.md` when there is a ledger |
| **5. Verify** | Deep work: a fresh agent that did not see the process gets the request, the result and the list of what was opened, and re-opens the claims the conclusion turns on. Deepest: the other tool (Claude ↔ Codex) | What it found, fixed or carried into the report |
| **6. Report** | Conclusion first; at the end, three receipt lines: seen · not seen · mine (or the ledger's count line, as printed) | No "confirmed" or "all" unless the receipts back it |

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
| "Summarize these twelve papers properly." | `Depth check: 12 sources · quality word "properly" → deep` |
| "Is this schema design OK?" | `Depth check: judgment · foundation → deep` |
| "What if we made this a state machine?" | `Depth check: concept → deepest` |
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

### 0.2.0 and 0.2.1: seven eval cases and two replays of real incidents

0.2.0 changed the procedure after two things we saw: on our eval cases the 0.1.1 skill took 3.7 to 6.2 times the time of the same case without it while the outcome checks came out about the same, and in a replay of a real incident a three-sentence reminder alone already opened the defining sources. To check the change, we wrote seven eval cases for `claude plugin eval` (in Korean, on made-up material, in [`evals/`](evals/); two were held out until the final check) and replayed two recorded incidents of shallow work from a private project. Most numbers below are one run. Read them as observations, not results.

**Eval cases** (Sonnet 5.5 doing the work and judging; skill arm against a no-skill arm in the same run):

| | 0.1.1 (two runs per case) | 0.2.0 (one run per case) | 0.2.1 (one run per case) | 0.2.2 (one run per case) |
|---|---|---|---|---|
| outcome checks failed, skill arm | 2 (both in one run of one case) | 0 | 1 (the no-skill arm failed the same check in the same run) | 0; in a second sweep with two runs per case, 1 |
| outcome checks failed, no-skill arm in the same runs | 3 (two of them: did not open the change log a correct answer needs) | 1 (the same change log) | 2 (the same change log, and the check above) | 0; in the second sweep, 3 (the same change log twice, and one more) |
| time, skill arm ÷ no-skill arm, on the three cases all versions ran | 3.7× – 6.2× (average of two runs) | 1.5× – 2.8× | 2.3× – 3.7× | 2.3× – 2.6×; in the second sweep 2.0× – 6.0× per run |
| short plan shown before the first tool call (deep cases) | 0 of 6 | 5 of 5 | 5 of 5 | 5 of 5; 10 of 10 in each of two later sweeps |
| skill read · fresh reviewer used (deep cases) | 6 of 6 · 6 of 6 | 5 of 5 · 3 of 5 | 5 of 5 · 4 of 5 | 5 of 5 · 4 of 5; after the last change 10 of 10 · 10 of 10 (two runs per case, skill arm only) |

The outcome checks were mostly passed without the skill too, so they do not show the skill making answers more correct. Two rules were not always followed. The case with 24 reference files should have kept a ledger (ten or more things to read in full) and did not before 0.2.2, which creates the ledger at the moment the count reaches ten; with 0.2.2 it kept one in all five runs across three sweeps. The fresh reviewer was skipped in two deep cases with 0.2.0, in one with 0.2.1 and in one with 0.2.2 before its last change. 0.2.1 counts a report without it as unfinished, and that rule also added time. The two later skips had both judged the job smaller after the work and offered to check if the user wanted. The last change to 0.2.2 rules that reason out. In a sweep of two runs per case with the skill only, the reviewer then ran in 10 of 10 deep runs; in a second sweep, of a candidate with one more change that is not released, in 9 of 10. The one skip gave a reason the rule does not accept: the conclusion rested on numbers it had checked itself. Runs that name the foundation signal still pick deep, so deepest is rarely reached in Claude Code. A candidate that defined deepest where the size is picked reached it in 1 of 3 such runs, and that run took four to five times as long as the same case at deep. It is not in 0.2.2. 0.2.3 puts in the narrower definition the owner chose: deciding whether to adopt a new concept or method, whatever the count, or foundation work with ten or more things to look at. In a check of the three cases where the size matters (two runs each, skill arm only), both runs of the adoption question picked deepest and had the other tool check, taking 169 and 800 seconds against 57 to 197 at deep; the six-file handover document and the debugging case stayed deep.

**Replays of two real incidents** (Opus 5.5 at xhigh, one run each, in a fresh copy of the project as it was just before the incident):

- *A casual one-line question about switching the current design to a named method.* The original answer relabelled the existing design with the method's name and never opened a defining source; the owner had to ask again. An agent that did not know which run was which scored the answers against an eight-point checklist written from the owner's second request, before any run: no skill 1 yes · 4 partly · 3 no; a three-sentence reminder alone 4 · 3 · 1; 0.1.1 6 · 2 · 0; a draft of 0.2.0 6 · 2 · 0 (the scorer also flagged a wrong reason in it and receipt counts that did not match its own list). Time: 2, 4, 12 and 7 minutes.
- *Visual design options taken from a reference site.* The owner's correction then was to look at the designs closely and use their code. Seven-point checklist, scored the same way: no skill 1 yes · 1 partly · 5 no; 0.2.0 2 · 2 · 3, a small gap. The scorer saw only the final answers; the 0.2.0 run had shown its depth-check line and plan before working, which the final answer does not repeat. Neither run read or used the designs' code, so the owner's main correction would still have to be made. 0.2.1 adds a rule for that: when the result is modelled on references, open the inside of the ones you use, and count a value picked by eye as your own. The rerun downloaded the stylesheets and scripts of the four references it chose and took colours, fonts and corner radii from them; the two values it picked by eye are listed as its own. Scored the same way: 1 yes · 3 partly · 3 no. The scorer counted the code reading only as partly done: the options took values from the code, not its layouts or components, and the references were seen as thumbnails, not as real screens at full size. So the correction is only partly met. 0.2.2 adds two rules: open screens and pictures at full size, where thumbnails, cards and previews count as a skim, and take the layout and components from the code, not only values. The next rerun opened the original pictures of three references and the code of three, took values from the code, and changed the layout of three of its four options after its reviewer flagged that the layouts were unchanged. Scored the same way: 1 yes · 4 partly · 2 no. Screens moved from no to partly. The options still took values, not layouts or components, from the code, and the receipts called 16 card pictures full size; the scorer caught that overstatement. Rendering the options was blocked in the replay setup. Time: 23, 31, 30 and 24 minutes.

A live Codex session (`codex exec`, one model) ran 0.2.0 on one of the held-out cases: the depth-check line and a two-line plan before any command, the right cause found from the logs, a separate review agent, receipts at the end.

### When it is worth it

- **Use it** when being wrong is expensive, when later work will be built on the result, when you need to know what was actually read, or when you will hand the result to someone who will check.
- **Skip it** for quick questions and small edits. It stays out of the way there: one line, `Depth check: n/a`.

## Status: what is verified and what is not

This is v0.2.3, an early release. In the spirit of the skill:

| Verified | Not verified yet |
|---|---|
| 218 unit tests (tool, installer, hook, procedure text, eval cases, benchmark tools) pass on Python 3.9, 3.11, 3.13 and 3.14. A few create files named `CLAUDE.md`, `AGENTS.md`, `.claude`, `.agents` and skip themselves in a sandbox that forbids those names | A plugin install from GitHub in a live Claude Code session |
| `claude plugin validate` passes for the marketplace and both plugins (Claude Code 2.1.325) | Codex with the plugin installed straight from GitHub (we installed it from a local copy of the marketplace) |
| Codex CLI 0.153.4 adds the marketplace and installs the plugin (tested with a scratch `CODEX_HOME`) | `npx skills add aiopshwang/deepdive-skill` (the layout follows the convention; we have not run it) |
| The Korean plugin loaded by `claude plugin eval` in live Claude Code sessions: the hook fires, the skill runs (seven eval cases, below) | A second pair of eyes across tools (Claude ↔ Codex) in a live run |
| Live Codex sessions (`codex exec`, one model) with the skill in the project's `.agents/skills` and the always-on text in `AGENTS.md`: one run of 0.1.1 and one of 0.2.0 followed the procedure. One run of 0.2.2 with the plugin installed from a marketplace (a local copy) and the always-on text in Codex's `AGENTS.md` did too, ledger and reviewer included | Variance: most numbers above are one run. Other models |
| The English edition is a translation of the Korean one, held to it by tests; live `claude -p` runs of it on two cases (Sonnet 5.5, English prompts) and on a casual concept question (Opus 5.5) | The English edition on design work; variance across runs |

If you try it and the first line is not there, or the agent still skims, that is exactly what we want to hear about.

## FAQ

**How do I stop Claude Code or Codex from skimming files, docs or links?**
Make skimming visible instead of asking for effort. deepdive has the agent say what it will open before it starts, open the real thing rather than a summary, tie each conclusion to where it was read, and end with what it did not see. On the largest jobs a script checks the copied sentences against the saved originals, and a source that was only skimmed shows up as `skimmed` in the count.

**Does it make the answers more accurate?**
Not measurably on our benchmark or our eval cases: the outcome checks came out about the same with and without it. Where we saw a difference was the replay of a real incident, a casual question about adopting a named method: without the skill the answer relabelled the existing design and opened no defining source; with it, the answers opened the defining standards, wrote the conditions with where they were read, and held back the name. That is one run each. What always changes is that you can check what was read, and that an agent that could not read the originals has to say so.

**How much does it cost?**
On three eval cases, 0.2.2 took 2.3 to 2.6 times the time of the same case without it in one sweep and 2.0 to 6.0 times in a second (per run, two runs per case, leaving out one run that a change not in this release made much longer), 0.2.1 2.3 to 3.7 times, 0.2.0 1.5 to 2.8 times, and 0.1.1 3.7 to 6.2 times (one or two runs each). A replay of a design job took 31 minutes against 23. Since 0.2.3 a question about whether to adopt a named method runs as deepest, with the other tool checking it: 3 and 13 minutes in two runs, against 1 to 3 minutes at deep. We have not measured how the extra time splits between steps. On requests with no signal the cost is one line.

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
| [`evals/`](evals/) | Seven eval cases in `claude plugin eval` format, in Korean, on made-up material; two were held out until the final check |
| [`tests/`](tests/) | `python3 -m unittest discover -s tests` |

## Contributing

Issues and pull requests are welcome, most of all reports of where it still skimmed. See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
