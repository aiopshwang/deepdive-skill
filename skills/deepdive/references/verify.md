# Second pair of eyes

What the working agent missed is not visible to that agent's own check. So Deep and Deepest work is looked at by other eyes that did not see how it was made.

## Who looks

| Size | Who | How to call |
|---|---|---|
| Light | you | before answering, hold each sentence of the report against what you did |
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

If the project's rules fix the model and the reasoning level, follow them. If the default model is refused, name one you can use: `-m <model>` for Codex, `--model <model>` for Claude Code. Flags can differ between versions of the tools. If one fails, check `--help`.

## What to hand over, and what not to

- Hand over: the request, verbatim (with any earlier words of the requester that still apply), the result (the file's path, or the whole text of the reply if there is no file), and the list of what you opened (addresses, paths). With a ledger, its path.
- Do not hand over: how you worked, why you did it this way, or a summary of your conclusion. A verifier held inside your frame misses what you missed.

## The brief

Fill in only the `{…}` and use it as it is. Add nothing.

```
You are checking someone else's finished work. You did not see how it was made. Do not trust its report; trust only what you open yourself.

The request, word for word (with any earlier words of the requester that still apply):
<<<
{the request, verbatim}
>>>

The result: {the result's path, or the whole text of the reply}
What the worker says it opened: {the list of what was opened, or the ledger's path}

Do these five things, in order.

1. Requirements. Compare the request with the result. List anything that was asked for and is missing.

2. Decisive claims. Pick three to five claims that would change the conclusion, or the requester's choice, if they were wrong. Include claims that name no source. For each one, open the page, file, code or screen yourself; if the list does not have the original, look for it. Check that the source says this, in this context, under these conditions, in this version. Answer same / different / could not check and give the exact place you looked. If what the worker opened is a ledger, take the claims from its section "Sources" and compare them with the evidence on each line; quotes on lines with an "original" were already found in that saved original by a tool, so check instead whether they were read correctly.

3. Conditions. If the result adopts a named concept, method, standard or tool, or judges by one, take each condition it states and apply it to the result itself, not to what the report claims.

4. Words against work. List each place where the wording is stronger than what was opened supports (for example "confirmed", "all", "based on", "referred to"), each disagreement between sources that was left unresolved, and each part written as if it came from a source when it did not.

5. Play the requester. Read the request again as the person who wrote it, then look at the result closely. Name up to three things that person would push back on first, the most serious first, and say what a deeper version would have done instead. Do not pad: fewer than three is fine.

Rules: this is read-only, so change nothing. Do not soften what you find. If everything holds, say so plainly, and say exactly what you checked and what you could not check. Answer in the language of the request, findings first, in under 300 words.
```

The tool (`ledger.py count`) checks only that quoted sentences exist in the saved original. Whether they were read correctly is the verifier's job.

## What to do with what comes back

1. For each claim marked different, re-open it yourself. If you were wrong, fix the result.
2. Where the words are stronger than the work, tone the words down or do the work that backs them.
3. What the requester would push back on: fix it if you can. If you cannot, put it under "Not seen" in the report as it is.
4. If you think the verifier is wrong, show why with the real thing and say so in the report. Nothing is passed over quietly.
5. In the report, say in one line who looked, what they re-opened and what they found. With a ledger, also write it under `## Verification` in the ledger.
