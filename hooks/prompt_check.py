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
        "[deepdive] 일하기 전에 깊이 점검을 하고, 답의 첫 줄에 `깊이 점검:` 한 줄을 적는다. "
        "신호 다섯: 자료(자료를 찾아봐야 하거나, 받은 자료에서 찾거나 만든다) · "
        "개념(이름 붙은 개념 · 방법 · 표준 · 도구를 들이거나, 그것으로 판단한다) · "
        "판단(검토 · 비교 · 원인 찾기를 맡는다) · 품질 말(잘 · 제대로 · 꼼꼼히 · 효율적으로 같은 말이 붙었다) · "
        "바탕(결과 위에 뒤의 일이 쌓인다). "
        "하나라도 해당하면 deepdive 스킬을 읽어 그 절차대로 한다. 가볍게 던진 말이어도 같다. "
        "없으면 `깊이 점검: 해당 없음` 이라고 적는다."
    ),
    "en": (
        "[deepdive] Before working, run the depth check and write one `Depth check:` line as the first line of your reply "
        "(in the user's language). Five signals: Material (you must find sources, or you are given some to work from) · "
        "Concept (a named concept, method, standard or tool is being adopted, or used to judge) · "
        "Judgment (a review, a comparison, or finding a cause) · "
        "Quality words (properly, thoroughly, carefully, efficiently and the like) · "
        "Foundation (later work will be built on the result). "
        "If any is present, read the deepdive skill and follow its procedure, even if the request sounds casual. "
        "If none, write `Depth check: n/a`."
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
