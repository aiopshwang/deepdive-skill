# The ledger format

The ledger is the file where you write down what you decided to look at, and what you actually looked at and how deeply, so that someone else can re-open it and compare. `ledger.py count` reads this file to count, so keep to the format below.

A ledger is written in English (the default) or in Korean (`init --lang ko`). The tool reads both vocabularies and answers in the language of the ledger.

## Create · fetch · fill · count

```
python3 <this skill's folder>/scripts/ledger.py init <short task name>      # creates .deepdive/<date>-<name>/ledger.md
python3 <this skill's folder>/scripts/ledger.py fetch <ledger> <url …>       # saves originals into sources/ next to the ledger and adds the lines
python3 <this skill's folder>/scripts/ledger.py fill <ledger> [notes file]   # fills many lines at once and counts right away
python3 <this skill's folder>/scripts/ledger.py count <ledger>               # prints the count line and anything flagged
```

`init` creates `.deepdive` under the current folder. To put it elsewhere, pass `--dir <folder>`. If the project says where working files go, pass that place.

### Saving originals (`fetch`)

- For each URL, the page as received goes to `sources/S01.html` and the reading text taken out of it goes to `sources/S01.txt`. Read the `.txt`. If the page has a `<main>` or an `<article>`, only the text inside it is taken.
- It adds a line under Sources: `- [ ] S01 | what: <url> | plan: read | original: sources/S01.txt`. Change the planned depth with `--plan skim`.
- With no URL, it fetches the URLs that already have a line but no original. For many URLs, put one per line in a file and pass `--list <file>`.
- It tells you which same-site links on the saved pages are not in the ledger yet, and writes them to `sources/links.txt`. Pick the ones worth looking at and fetch again. To fetch them all, pass `--list sources/links.txt`.
- A URL that could not be fetched stays as a `[ ]` line. Get it another way, or change it to `[!]` and say why.
- Things that are not text (PDFs, images) are saved as received. To have quotes checked, point `original` at a text version.

### Filling many lines at once (`fill`)

Pass one `id | depth | evidence | got` per line. With no file, it reads standard input.

```
python3 <this skill's folder>/scripts/ledger.py fill <ledger> <<'NOTES'
S01 | read | "a sentence from the back half of the original, verbatim" | what you got from it
S02 | skim | "the title on the first screen, verbatim"
S03 | missed | the server answers 404
NOTES
```

- The second column is one of `skim` · `read` · `dissect` · `missed`. With `missed`, the third column is the reason.
- Passing a line that is already filled replaces it.
- After filling, it prints what `count` prints, so you see what is flagged on the spot.

## Line formats

Five sections are machine-read. One item per line, fields separated by ` | `. Do not use a pipe inside a value.

### `## Sources`

```
- [ ] S01 | what: <url or path> | plan: read
- [x] S02 | what: <url or path> | plan: dissect | done: dissect | evidence: <something you can only know by opening it> | got: <what you took from it>
- [!] S03 | what: <url or path> | plan: read | why: <why it could not be seen>
```

- `[ ]` not looked at yet · `[x]` seen · `[!]` could not be seen.
- The depth is one of `skim` · `read` · `dissect`. A summary or an excerpt (search results, tools that summarize a page) is a `skim`. `read` means you got the original.
- `what` is a URL or a path someone else can open as it is.
- `[x]` needs `done` and `evidence`. `done` is the depth actually reached. If it was shallower than planned, write the shallower one.
- `evidence` needs a copied sentence (in quotes) or a number (line, page, value). Without one, the tool flags the line.
- `original` is where the saved original is, as a path from the ledger's folder. A text that continues over several pages is written with commas (`original: sources/S03.txt, sources/S04.txt`). If `what` is a file on this machine, that file is the original and nothing more is written.
- A file on this machine named in `what` is held to the same rules as a saved original. It is compared as it is when you count: if it will change or move before then, save a copy under `sources/` and point `original` at it. A path to a file in `what` (a folder and a file name, such as `docs/plan.md`) with nothing behind it is flagged. To claim only part of a file, name the part (`what: libA/retry.py lines 40–88`); such a line is checked only for a quote or a number.
- On a line with an original, the tool checks the quotes in the evidence (`"…"` · `` `…` `` · `「…」`, six characters or more) against it. Whitespace and line breaks may differ. Write a skipped stretch as `…`. A sentence that is not in the original is flagged.
- To mark a line with an original (in `original`, or a file named in `what`) as `read` or `dissect`, it needs at least one quote, and one of them must be in the back half of the original. If you did not read to the end, mark it `skim`. An original shorter than 100 characters (not counting whitespace) is not asked for a back-half quote; such lines are counted in the count line as "too short to ask".
- A URL (`http…`) marked `read` or `dissect` with no `original` is flagged. For things that cannot be saved, such as something you can only see on a screen, write `original: none(reason)`. Such lines are counted apart as "read without an original".
- No `[ ]` may be left before the report. Look at it, or change it to `[!]` and say why.

### `## Conditions` (only when adopting a concept or a method)

```
- [x] C1 | condition: <what it must have> | from: S02 | where: <which part of the result satisfies it>
- [ ] C2 | condition: <what it must have> | from: S02, S04
```

- `from` is the Sources id the condition was read in. It must be a seen (`[x]`) line.
- `[x]` means met, and needs `where`. `[ ]` means not met, and goes into the report as it is.

### `## Conflicts`

```
- <what differs> | side: S07 | why: <why that side is right now>
```

- Places where sources disagree. If there are none, write `- none`.
- If you could not settle it, write `side: undecided` and put it in the report. A line without `side` is flagged.

### `## Roots`

```
- R1 | part: <a major part of the result> | root: S02, S05
- R2 | part: <a major part of the result> | root: mine
```

- `root` is the Sources ids that part came from. If it did not come from the sources, write `mine`.
- If any line was seen, there must be at least one root line. Otherwise the tool flags it.
- A part whose roots are all `skim` was built on the surface. The tool flags it. Look deeper, or say so in the report.

### `## Deferred`

```
- <what was deferred or dropped> — <why>
```

If there is nothing, write `- none`.

## Sections for people

`## Request` · `## Strong reading vs cheap reading` · `## Done when` · `## Before looking` · `## What changed after looking` · `## Verification` are written as prose. The tool does not count them.

## What counts as evidence

| Evidence | Not evidence |
|---|---|
| `retry.py lines 40–88: exponential backoff, cap 30s, no jitter` | `checked the code` |
| `section 3.2: "read-after-write is guaranteed only within a session"` | `read the docs` |
| `pricing page: 3 columns, only the middle one has a 2px border, 24px between columns` | `looked at the screen` |
| `page 12, figure 4: at n=40 the error bars overlap` | `consulted the paper` |

There is one test. Someone else must be able to re-open that place and tell whether what is written is right or wrong. On a line without an original, the tool only looks for a quote or a number. On a line with an original, it also checks that the quoted sentences are in the original and that one comes from the back half. A file on this machine named in `what` is an original too. Whether the sentences were read correctly is for the second pair of eyes.

When any line has an original, the count line gets a part like `checked against originals: 12 lines — 15 of 15 quotes found · quoted from the back half 8 / 8 · too short to ask 1`. "Quoted from the back half" counts only the lines marked `read` or `dissect` that were asked.

## A filled-in example

Request: "Compare these three retry libraries properly and tell me which one to use."

```
## Sources
- [x] S01 | what: libA/retry.py | plan: dissect | done: dissect | evidence: lines 40–88: exponential backoff, cap 30s, no jitter. Exceptions are accepted only as a tuple · the loop ends `return min(cap, base * 2 ** attempt)` | got: no jitter, so concurrent retries bunch up
- [x] S02 | what: libB official docs, "Backoff" chapter | plan: read | done: read | evidence: "full jitter is the default since 2.0" · max_delay defaults to 60 in the settings table | got: jitter is the default
- [x] S03 | what: libB/backoff.py | plan: dissect | done: read | evidence: lines 112–140 `delay = random.uniform(0, cap)` | got: the docs and the code agree
- [!] S04 | what: libC benchmark repository | plan: dissect | why: the repository went private, 404

## Roots
- R1 | part: the "jitter" row of the comparison table | root: S01, S02, S03
- R2 | part: the advice "B fits our traffic better" | root: mine

## Deferred
- libC performance numbers — the benchmark could not be opened (S04)
```

Counting this ledger gives:

```
Ledger: 4 sources — 1 dissected · 2 read · 0 skimmed · 1 missed · 0 pending | shallower than planned 1 | my own parts 1 / 2 | deferred 1
```
