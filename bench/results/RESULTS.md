# Results — December 2026

One request, three runs, one model.

**When the originals could be fetched, the model read every page and got the same facts right with or without the skill. The skill did not make the answer more correct. It made the answer checkable, for about twice the time.**

| | no skill | skill, before | skill, v0.1 |
|---|---|---|---|
| pages fetched (server log) | 48 / 48 | 48 / 48 | 48 / 48 |
| facts correct · wrong · not stated (of 14) | 13 · 0 · 1 | 13 · 1 · 0 | 13 · 0 · 1 |
| time | 4 min 32 s | 10 min 35 s | 9 min 36 s |
| tokens | 79,704 | 169,457 | 142,436 |
| tool calls | 15 | 41 | 28 |
| requests to the server | 59 | 117 | 62 |
| who checked the quotes | nobody | the agent, with a script it wrote itself (102 quotes) | the bundled tool (106 of 106) |
| answer · ledger size | 12 KB · none | 20 KB · 27 KB | 19 KB · 27 KB |

- "skill, before" is the procedure as it was before the ledger tool could save originals, fill lines in bulk and check quotes. "skill, v0.1" is what this repository ships (the Korean edition was used).
- The one fact nobody got is F14, "four words". Two runs listed the words without saying how many; one said "five". The planted traps (six facts with a stale value elsewhere on the site) were all resolved correctly by all three runs.
- All three answers use words that exist only on the two correction pages: the errata numbers E-01 to E-03, and two phrases from the changelog. So those pages were read, and not merely fetched.
- v0.1 against "before": 16% fewer tokens, 32% fewer tool calls, 9% less time. v0.1 against no skill: 1.8 times the tokens, 2.1 times the time.
- The ledger is longer than the answer. That is where the skill's cost goes.

## What the v0.1 run left behind

Its report ended with the line the tool printed. Re-counted with the current tool:

```
장부의 수: 볼 것 48 — 뜯어봄 18 · 읽음 30 · 훑음 0 · 못 봄 0 · 아직 0 | 원문과 맞댄 줄 48 — 따온 곳 106 가운데 106 맞음 · 뒤쪽까지 따온 줄 48 / 48 | 조건 7 가운데 7 채움 | 어긋난 곳 9 | 내가 지은 부분 1 / 14 | 미룬 것 3
```

The same ledger with English keywords counts the same:

```
Ledger: 48 sources — 18 dissected · 30 read · 0 skimmed · 0 missed · 0 pending | checked against originals: 48 lines — 106 of 106 quotes found · quoted from the back half 48 / 48 | conditions 7 of 7 met | conflicts 9 | my own parts 1 / 14 | deferred 3
```

You can re-count it yourself:

```
python3 skills/deepdive/scripts/ledger.py count bench/results/c-skill-after/ledger.md
```

## Files

| File | What |
|---|---|
| `a-no-skill.answer.md` · `b-skill-before.answer.md` · `c-skill-after.answer.md` | the three answers, as written (Korean) |
| `c-skill-after/ledger.md` · `c-skill-after/sources/` | the v0.1 run's ledger and the 48 originals it saved |
| `a.server.log` · `b.server.log` · `c.server.log` | what each run fetched; count with `python3 bench/tally.py` |
| `grading.md` | the verdict for each of the 14 facts, with the line number and the words quoted from each answer (Korean) |
| `../key.md` | the grading key, written before the answers were seen (Korean) |

## How it was run

- Each run was started through Claude Code's subagent tool, asking for Opus 5.5 at "xhigh" effort. The harness does not report which model actually ran.
- The skill was not installed. Its always-on text and its description were put into the request, and the skill folder was given as a path. So this measures "an agent that follows the skill's text", and not "the skill fires when installed".
- One run per arm. The "before" run shared the machine with the "no skill" run; the v0.1 run ran alone, so its time may be slightly favoured. Tokens and tool calls are less affected by that.
- The v0.1 run was started twice. The first attempt was cut off by a usage limit while it was reading. The numbers are from the second run, started from scratch.
- Subagents inherit the launching session's working folder and its memory notes. The text of the site and the grading key were kept outside that folder during the runs, and each run's output was moved out before the next run started.
- Redactions in the published files: local paths are replaced with `<workdir>`, and the five places that referred to the tester's private working rules or habits (one in each of the two skill answers, three in the ledger) are replaced with `[가림: …]`. Nothing else was changed, and the line numbers are intact.
- When the v0.1 run happened, its count line said `뒤쪽까지 따온 줄 15 / 15`. At that time the tool skipped the back-half check for originals under 400 characters without saying so, which was 33 of the 48 lines. A review caught it. The threshold is now 100 characters, and skipped lines are counted in the line. Re-counting the same ledger gives 48 / 48.
- The first write-up said "14 of 14" for all three runs, with no per-fact sheet. A review caught that too. Grading F14 by the letter of the key gives 13.

## What this does not show

- Whether the skill helps on other tasks, with other models, at lower effort, or in Codex.
- What happens when the originals cannot be fetched. An earlier, separate probe went differently: a web research question, in a sandbox that blocked the source sites. The run without the skill answered from search summaries and did not say that it had read no original. The run with the skill opened by saying it had read none of its 19 sources in the original. That was one run each, and its records are not in this repository.
- Whether an installed skill fires reliably in a live session.
- Anything about variance. Each arm ran once.
