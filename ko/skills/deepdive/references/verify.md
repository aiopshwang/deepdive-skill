# 확인하는 눈

일한 에이전트가 놓친 것은 그 에이전트의 점검표로는 보이지 않는다. 그래서 「깊게」와 「가장 깊게」는 그 일의 과정을 모르는 다른 눈이 본다.

## 누가 보나

| 크기 | 누가 | 어떻게 부르나 |
|---|---|---|
| 작게 | 스스로 | `ledger.py count` 를 돌리거나, 장부가 없으면 보고의 말을 한 것과 한 줄씩 맞댄다 |
| (모든 크기) | 도구 | `ledger.py count` 가 원문이 있는 줄의 따온 문장을 원문과 맞댄다. 확인하는 눈은 이것을 다시 하지 않는다 |
| 깊게 | 이 대화를 모르는 새 에이전트 | 하위 에이전트 기능이 있으면 그것으로 띄운다. 없으면 같은 도구를 새로 띄운다 |
| 가장 깊게 | 다른 도구 | Claude Code 에서 일했으면 Codex 가, Codex 에서 일했으면 Claude Code 가 본다 |

프로젝트의 규칙이 하위 에이전트나 다른 도구를 쓰기 전에 묻게 하면, 먼저 묻는다. 도구가 없어서 정해진 눈을 쓸 수 없으면 한 단계 낮은 눈으로 하고, 보고에 그렇게 적는다. 보기: 「다른 도구를 부를 수 없어서 새 에이전트가 확인했습니다.」

## 띄우는 법

지시문을 파일로 쓴 뒤 넘긴다. 읽기만 하게 띄운다.

```
# Codex 를 띄울 때 (지시문은 표준 입력으로 넘긴다)
codex exec --sandbox read-only --skip-git-repo-check < <지시문 파일>

# Claude Code 를 띄울 때
claude -p --permission-mode plan < <지시문 파일>
```

모델과 추론 등급은 프로젝트의 규칙이 정해 두었으면 그대로 따른다. 플래그는 도구의 판에 따라 다를 수 있다. 안 되면 `--help` 로 확인한다.

## 넘기는 것과 넘기지 않는 것

- 넘긴다: 요청 원문(글자 그대로) · 장부의 경로 · 결과물의 경로.
- 넘기지 않는다: 일한 과정의 설명, 왜 이렇게 했는지의 변명, 내가 낸 결론의 요약. 확인하는 눈이 내 틀에 묶이면 내가 놓친 것을 똑같이 놓친다.

## 지시문

`{…}` 만 채워서 그대로 쓴다. `{K}` 는 「볼 것」이 열 줄 이하이면 3, 넘으면 다섯 줄에 하나꼴(많아도 8)이다.

```
You are checking someone else's finished work. You did not see how it was made. Do not trust its report; trust only what you open yourself.

The request, word for word:
<<<
{요청 원문}
>>>

Files:
- Ledger (what the worker says it looked at, and the evidence for each line): {장부 경로}
- Result: {결과물 경로}

Do these four things, in order.

1. Re-open sources. Pick {K} lines from the ledger section "볼 것": the ones the result leans on most, plus at least one whose evidence looks thin. Open each source yourself and compare what you see with the evidence written on that line. For each, answer 맞음 / 다름 / 열 수 없음 and say what you saw. Lines with an "원문" file were already checked by a tool for one thing only: the quoted sentences exist in the saved original. For those lines, do not re-check the quotes; check instead whether the worker read them correctly (does the source, read in full, say what the result says it says?). Prefer lines without "원문" when picking.

2. Check the conditions. If the ledger has a section "진짜의 조건", check every condition against the result itself, not against what the ledger claims.

3. Compare words with work. Read the result and any report that comes with it. List each place where the wording is stronger than the ledger supports, for example "확인했다", "전부", "~ 기반", "참고했다".

4. Play the requester. Read the request again as the person who wrote it, then look at the result closely. Name up to three things that person would push back on first, the most serious first, and say what a deeper version would have done instead.

Rules: this is read-only, so change nothing. Do not soften what you find. If everything holds, say so plainly and say exactly what you checked. Answer in the language of the request, findings first, in under 300 words.
```

## 돌아온 것을 다루는 법

1. `다름` 이 나온 줄은 내가 다시 열어 본다. 내가 틀렸으면 장부와 결과물을 고친다.
2. 「말이 센 곳」은 말을 낮추거나, 그 말을 받칠 일을 마저 한다.
3. 「요청한 사람이 짚을 것」은 고칠 수 있으면 고친다. 못 고치면 보고의 「못 한 것」에 그대로 올린다.
4. 확인하는 눈이 틀렸다고 보면, 까닭을 실물로 보이고 보고에 적는다. 조용히 넘기지 않는다.
5. 장부의 `## 확인` 에 누가 봤고, 어느 줄을 다시 열었고, 무엇을 찾았는지 적는다.
