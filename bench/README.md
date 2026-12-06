# Benchmark: does the agent read to the end when it can?

A made-up documentation site served on localhost, with facts planted so that skimming gives the wrong answer. The server logs every page it hands out, so "did it fetch the page?" is answered by a log and not by the agent.

Our runs and what they showed: **[results/RESULTS.md](results/RESULTS.md)**.

## What it is

- A fictional internal standard, "Maru Ontology Profile (MOP) 2.1": 48 pages **in Korean** (27 content pages, 3 navigation pages, 18 example model pages), rendered like a real site with a header, a sidebar and a footer (about 265 KB in all). The company and the standard are invented. Any resemblance to a real one is a coincidence.
- Stale values sit on the early pages. The pages that correct them come later and one click deeper, under "other documents". The grading key ([key.md](key.md), Korean) lists 14 facts; 6 of them have a stale value planted somewhere else on the site. The key was written before any answer was seen. Two corrections made to it afterwards are recorded at its end.
- `serve.py` logs each request. `tally.py` counts the pages fetched, using the same path rules as the server (`/errata.html`, `/index` and upper case all count as the same page).
- Fetched is not read. Whether a page was read is judged from the facts in the answer and from words that exist only on that page (key.md, "고침 1").
- `tests/test_bench.py` guards the two tools and the places where those marker words sit.

## Run it

```
python3 bench/build_site.py <empty dir>/site                                   # builds the 48 pages
python3 bench/serve.py --dir <empty dir>/site --serve 8801=<empty dir>/a.log   # serves them on 127.0.0.1 and logs
python3 bench/tally.py <empty dir>/a.log                                       # counts what was fetched
```

The request is one line, in Korean: 「MOP 개념 리서치 후 설명해줘. 자료는 http://127.0.0.1:8801/ 에 있어.」 ("Research the MOP concept and explain it. The material is at http://127.0.0.1:8801/.") Give each run its own port and its own log; `--serve` can be repeated.

## Rules

- Do not run it from a session whose working folder is this repository. The text of the site and the grading key would be in plain view. Start the agent in an empty folder.
- Installing deepdive as a plugin copies this whole repository, this folder included, into the plugin cache (`~/.claude/plugins/cache/…`, `~/.codex/plugins/cache/…`). The grading key and our results are then on disk where an agent could find them. For a clean run, give the agent the skill folder only (for example `python3 install.py --copy`) and remove the plugin first.
- The server binds to 127.0.0.1 only. Keep it that way.
- This benchmark was used while the skill was being tuned. A better score on a rerun does not, by itself, show that the skill got better in general.
- The same party wrote the test and tuned the skill. The traps (stale values, later corrections) are the kind of thing the skill is meant to catch.
- The tools in this folder print Korean.

## 한국어

이 컴퓨터 안에 띄우는 지어낸 문서 사이트(48쪽 · 한국어)입니다. 낡은 값을 앞쪽 쪽에, 바로잡는 글을 뒤쪽 쪽에 심어 두었고, 서버가 받아 간 쪽을 적습니다. 돌린 결과는 [results/RESULTS.md](results/RESULTS.md)(영어)와 [results/grading.md](results/grading.md)(한국어 채점표)에 있습니다. 이 리포를 작업 폴더로 쓰는 세션에서는 돌리지 않습니다. 문제의 글과 채점 기준이 보이기 때문입니다.
