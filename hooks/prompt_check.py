#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Claude Code UserPromptSubmit hook: adds one line to every user message asking for the depth check.

    python3 prompt_check.py            answers in Korean when the message has Hangul in it, else in English
    python3 prompt_check.py --lang ko  always Korean (or: --lang en)

It also reports the signals a machine can find in the message (links, file paths, quality words).
The other signals (Concept, Judgment, Foundation) cannot be found mechanically; the agent looks for them.

In:  JSON on standard input; its `prompt` is the user's message.
Out: text on standard output; Claude Code adds it to the context of this turn.
A message that is only notices (finished background tasks, subagent reports) gets nothing.
On any error it prints nothing and exits 0: a hook must never block the work.

Standard library only. Python 3.9+.
"""
import json
import re
import sys

# The five signals mean the same as in always-on.md / always-on.ko.md (a test holds them together),
# so the hook alone turns the skill on without pasting anything into CLAUDE.md.
NUDGE = {
    "ko": (
        "[deepdive] 첫 도구를 부르기 전에, 사용자에게 보이는 글의 첫 줄에 `깊이 점검:` 한 줄을 쓴다: 찾은 신호 → 작게(볼 것 셋 이하, 개념 · 바탕 없음) · 깊게 · 가장 깊게(새 개념 · 방법을 들일지 정하는 일, 또는 볼 것이 열 개 이상인 바탕 일). 볼 것의 수를 모르면 깊게로 잡는다. 들일지 정하는 일은 볼 것의 수와 상관없이 가장 깊게다. "
        "신호 다섯: 자료(자료를 찾아봐야 하거나, 받은 자료에서 찾거나 만든다) · "
        "개념(이름 붙은 개념 · 방법 · 표준 · 도구를 들이거나, 그것으로 판단한다) · "
        "판단(검토 · 비교 · 원인 찾기를 맡는다) · 품질 말(잘 · 제대로 · 꼼꼼히 · 효율적으로 같은 말이 붙었다) · "
        "바탕(결과 위에 뒤의 일이 쌓인다). 앞에서 고른 것을 정하거나 짓자는 글은 그 신호를 이어받는다. "
        "없으면 `깊이 점검: 해당 없음`. 있으면 가볍게 던진 말이어도: 그 줄 아래에 열어 볼 것과 낼 것을 두세 줄로 쓰고 바로 시작한다. "
        "요약 · 첫 화면 말고 실물을 연다. 기억은 자료가 아니다. 결론마다 읽은 곳을 단다. "
        "개념이면 정의한 원전과 쓰는 곳을 열고, 그 이름으로 부를 조건을 읽은 곳과 함께 적고, 맞는지 스스로 판단한다. "
        "답 끝에 본 것 · 못 본 것 · 내가 지은 것을 적는다. "
        "깊게 · 가장 깊게면 그 줄 다음에 deepdive 스킬을 읽는다. 다른 눈의 확인과 장부는 거기에 있다."
    ),
    "en": (
        "[deepdive] Before the first tool call, make the first line the user sees a `Depth check:` line "
        "in their language: signals found → light (three things to look at or fewer, no Concept or Foundation signal), deep or deepest (deciding whether to adopt a new concept or method, or Foundation work with ten or more things to look at). If you do not know the count yet, pick deep. Deciding whether to adopt a new concept or method is deepest whatever the count. Signals: Material (you must find sources, or you are given some to work from) · "
        "Concept (a named concept, method, standard or tool is being adopted, or used to judge) · "
        "Judgment (a review, a comparison, or finding a cause) · "
        "Quality words (properly, thoroughly, carefully, efficiently and the like) · "
        "Foundation (later work will be built on the result). A message that settles or builds on an earlier choice inherits its signals. "
        "None: `Depth check: n/a`. Any, even in a casual request: say in two or three lines what you will open and hand back, then start. "
        "Open the real thing, not a summary or the first screen. Memory is not a source. Tie each point to where you read it. "
        "For a concept, open where it is defined and where it is used, write the conditions for the name with where you read them, "
        "and judge the fit. End with what you saw · did not see · made up yourself. "
        "Deep or deepest: read the deepdive skill right after that line. The second pair of eyes and the ledger are there."
    ),
}
FOUND = {
    "ko": "[deepdive] 기계가 이 글에서 찾은 것: {found}. 개념 · 판단 · 바탕은 기계가 찾지 못한다. 스스로 본다.",
    "en": "[deepdive] Found mechanically in this message: {found}. Concept, Judgment and Foundation cannot be found mechanically. Look for them yourself.",
}
WORDS = {
    "ko": {"links": "링크 %d", "paths": "파일 경로 %d", "quality": "품질 말 ", "open": "「", "close": "」"},
    "en": {"links": "links %d", "paths": "file paths %d", "quality": "quality words ", "open": '"', "close": '"'},
}

HANGUL = re.compile(r"[가-힣]")
LEADING_BLOCK = re.compile(r"\A\s*<([A-Za-z][\w-]*)\b[^>]*>.*?</\1>\s*", re.S)
LINK = re.compile(r"https?://[^\s<>\"')]+")
_SEG = r"[\w.\-가-힣]+"
_EXT = r"(?:md|txt|pdf|docx?|xlsx?|pptx?|csv|tsv|json|ya?ml|toml|py|ts|tsx|js|jsx|html|css|sql|sh|png|jpe?g)"
PATH = re.compile(
    r"(?<![\w/.~])/" + _SEG + r"(?:/" + _SEG + r")+"  # /a/b (a one-segment /name may be a command, so it is left out)
    r"|(?<![\w/.~])(?:~|\.{1,2})/" + _SEG + r"(?:/" + _SEG + r")*"  # ~/a · ./a/b · ../a
    r"|(?<![\w/.~\-])(?:" + _SEG + r"/)*[\w\-가-힣]+\." + _EXT + r"\b"  # a.md · docs/a.md
)
QUALITY = (
    (re.compile(r"(?<![가-힣])잘(?=\s)"), "잘"),
    (re.compile(r"제대로"), "제대로"),
    (re.compile(r"꼼꼼"), "꼼꼼히"),
    (re.compile(r"철저"), "철저히"),
    (re.compile(r"자세히|자세하게|상세히|상세하게"), "자세히"),
    (re.compile(r"효율적"), "효율적으로"),
    (re.compile(r"깊게|깊이\s?있게|심층"), "깊게"),
    (re.compile(r"\bproperly\b", re.I), "properly"),
    (re.compile(r"\bthorough(?:ly)?\b", re.I), "thoroughly"),
    (re.compile(r"\bcareful(?:ly)?\b", re.I), "carefully"),
    (re.compile(r"\brigorous(?:ly)?\b", re.I), "rigorously"),
    (re.compile(r"\bcomprehensive(?:ly)?\b|\bexhaustive(?:ly)?\b", re.I), "comprehensively"),
    (re.compile(r"\befficient(?:ly)?\b", re.I), "efficiently"),
    (re.compile(r"\bin[- ]depth\b|\bdeep[- ]dive\b|\bdeeply\b", re.I), "in depth"),
)


def is_notice(text):
    """A message made only of tag blocks (<name> … </name>) is a notice. One typed character makes it a request."""
    rest, cut = text, 0
    while True:
        m = LEADING_BLOCK.match(rest)
        if not m:
            break
        rest, cut = rest[m.end():], cut + 1
    return cut > 0 and not rest.strip()


def find_signals(text, lang="ko"):
    """The signals a machine can find, as a list of short pieces for a person to read."""
    w = WORDS[lang]
    found = []
    links = set(LINK.findall(text))
    if links:
        found.append(w["links"] % len(links))
    without_links = LINK.sub(" ", text)
    paths = set(m.group(0) for m in PATH.finditer(without_links))
    if paths:
        found.append(w["paths"] % len(paths))
    words = [label for pattern, label in QUALITY if pattern.search(without_links)]
    if words:
        found.append(w["quality"] + " · ".join(w["open"] + x + w["close"] for x in words))
    return found


def respond(raw, lang=None):
    """Build the text to print from what the hook received (JSON). Empty when there is nothing to say."""
    data = json.loads(raw) if raw.strip() else {}
    prompt = data.get("prompt") if isinstance(data, dict) else None
    if not isinstance(prompt, str) or not prompt.strip() or is_notice(prompt):
        return ""
    if lang not in NUDGE:
        lang = "ko" if HANGUL.search(prompt) else "en"
    lines = [NUDGE[lang]]
    found = find_signals(prompt, lang)
    if found:
        lines.append(FOUND[lang].format(found=" · ".join(found)))
    return "\n".join(lines) + "\n"


def main(argv=None):
    try:
        argv = sys.argv[1:] if argv is None else argv
        lang = argv[argv.index("--lang") + 1] if "--lang" in argv and argv.index("--lang") + 1 < len(argv) else None
        out = respond(sys.stdin.read(), lang)
        if out:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(out)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
