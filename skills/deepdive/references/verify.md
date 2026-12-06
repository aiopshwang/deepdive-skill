# Second pair of eyes

What the working agent missed is not on that agent's checklist. So Deep and Deepest work is looked at by other eyes that did not see how it was made.

## Who looks

| Size | Who | How to call |
|---|---|---|
| Light | you | run `ledger.py count`; with no ledger, hold each sentence of the report against what you did |
| (every size) | the tool | `ledger.py count` checks the quotes on lines with an original against that original. The verifier does not redo this |
| Deep | a fresh agent that has not seen this conversation | use the subagent feature if there is one; otherwise start the same tool anew |
| Deepest | a different tool | if the work was done in Claude Code, Codex looks; if it was done in Codex, Claude Code looks |

If the project's rules require asking before using subagents or other tools, ask first. If the tool for the required verifier is not available, go one level down and say so in the report. Example: "No other tool could be called, so a fresh agent verified it."

## How to launch

Write the brief to a file, then hand it over. Launch read-only.

```
# Launching Codex (the brief goes in on standard input)
codex exec --sandbox read-only --skip-git-repo-check < <brief file>

# Launching Claude Code
claude -p --permission-mode plan < <brief file>
```

If the project's rules fix the model and the reasoning level, follow them. Flags can differ between versions of the tools. If one fails, check `--help`.

## What to hand over, and what not to

- Hand over: the request (verbatim), the path of the ledger, the path of the result.
- Do not hand over: a description of how you worked, the reasons you did it this way, a summary of your conclusion. A verifier tied to your frame misses exactly what you missed.

## The brief

Fill in only the `{…}` and use it as it is. `{K}` is 3 when Sources has ten lines or fewer; above that, one in five lines (at most 8).

```
You are checking someone else's finished work. You did not see how it was made. Do not trust its report; trust only what you open yourself.

The request, word for word:
<<<
{the request, verbatim}
>>>

Files:
- Ledger (what the worker says it looked at, and the evidence for each line): {path of the ledger}
- Result: {path of the result}

Do these four things, in order.

1. Re-open sources. Pick {K} lines from the ledger section "Sources": the ones the result leans on most, plus at least one whose evidence looks thin. Open each source yourself and compare what you see with the evidence written on that line. For each, answer matches / differs / cannot open, and say what you saw. Lines with an "original" file were already checked by a tool for one thing only: the quoted sentences exist in the saved original. For those lines, do not re-check the quotes; check instead whether the worker read them correctly (does the source, read in full, say what the result says it says?). Prefer lines without "original" when picking.

2. Check the conditions. If the ledger has a section "Conditions", check every condition against the result itself, not against what the ledger claims.

3. Compare words with work. Read the result and any report that comes with it. List each place where the wording is stronger than the ledger supports, for example "confirmed", "all", "X-based", "used as reference".

4. Play the requester. Read the request again as the person who wrote it, then look at the result closely. Name up to three things that person would push back on first, the most serious first, and say what a deeper version would have done instead.

Rules: this is read-only, so change nothing. Do not soften what you find. If everything holds, say so plainly and say exactly what you checked. Answer in the language of the request, findings first, in under 300 words.
```

## What to do with what comes back

1. For a line that came back as "differs", re-open it yourself. If you were wrong, fix the ledger and the result.
2. Where the wording was too strong, tone it down, or finish the work that would back it.
3. What the requester would push back on: fix it if you can. If you cannot, put it under "not done" in the report as it is.
4. If you think the verifier is wrong, show why with the real thing and write it in the report. Nothing is passed over quietly.
5. Under `## Verification` in the ledger, write who looked, which lines were re-opened, and what was found.
