# Contributing

Thanks for looking. The most useful thing you can send is a report of where the agent still skimmed.

## Report a skim

If you said "that's shallow" (or 「겉핥기야」) and the agent appended a line to `.deepdive/field-log.md` in your project, open an issue and paste that line. It has what we need:

`date | tool | the request, verbatim | what was shallow | which step was skipped | the depth-check line at the time`

Remove anything private first. If the first line `Depth check: …` did not appear at all, say so, and include the output of `python3 install.py --check`.

## Change the skill

- There are two editions with the same procedure: English in `skills/deepdive/` and Korean in `ko/skills/deepdive/`. English is the reference. If you change one, change the other, or say in the pull request that you could not.
- `scripts/ledger.py` and `hooks/prompt_check.py` exist twice, once per edition, as identical copies. Edit the one under `skills/` or `hooks/`, then copy it over the one under `ko/`. A test fails if they differ.
- Do not put examples in the skill text that resemble the benchmark or a known failing case. The skill would then be memorising its own tests. A test checks for a few such words.
- Numbers written in the docs (example count lines, tables of what counts as evidence) are checked against the tool by tests. If you change wording that a test quotes, change the test with it.
- Do not strengthen a claim in a README without a measurement behind it. `bench/results/RESULTS.md` records what was measured and how.

## Run the tests

```
python3 -m unittest discover -s tests
```

Standard library only, Python 3.9 or later. A few tests create files named `CLAUDE.md` and `AGENTS.md` in a temporary folder and skip themselves where that is not allowed.

To check the plugin manifests, if you have Claude Code:

```
claude plugin validate .
claude plugin validate ko
```

To redraw the images and the icon: `python3 assets/make_assets.py`.

## Style

- Plain words, short sentences, conclusions first. This applies to the skill text most of all: an agent reads it on every deep task.
- The Korean edition is written in plain Korean, not translated word for word.
- New dependencies are not accepted. The tools must run with a bare Python.
