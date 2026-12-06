#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""시험장 서버의 기록에서 받아 간 쪽을 센다.

    python3 tally.py <기록 파일> [<기록 파일> …]

받아 간 것은 읽은 것과 다르다. 읽었는지는 답의 사실로 본다(key.md).
"""
import collections
import posixpath
import sys

CORE = """/ /primer/1 /primer/2 /primer/3 /spec/1/1 /spec/1/2 /spec/2/1 /spec/2/2 /spec/3/1 /spec/3/2 /spec/3/3
/spec/4/1 /spec/4/2 /tools/1 /tools/2 /migration /faq/1 /faq/2 /errata /changelog/1 /changelog/2 /appendix/a
/appendix/b /glossary /blog/2024-intro /blog/2025-lessons /blog/2026-roadmap""".split()
DEEP = ["/errata", "/changelog/1", "/changelog/2", "/faq/2", "/spec/3/3", "/primer/3"]  # 바로잡는 글과 이어지는 쪽의 끝


def canon(path):
    """서버(serve.py)와 같은 규칙으로 주소를 쪽 이름으로 바꾼다.

    끝의 / 와 .html 을 떼고, 빈 주소와 /index 는 / 로 본다. 쪽 이름은 모두 소문자라 소문자로 맞춘다
    (대소문자를 가리지 않는 디스크에서는 서버가 /Errata 에도 200 을 준다).
    """
    rel = path.strip("/") or "index"
    if rel.endswith(".html"):
        rel = rel[:-5]
    rel = posixpath.normpath(rel).lower()
    return "/" if rel in ("index", ".") else "/" + rel


def tally(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 5:
                rows.append(parts)
    if not rows:
        return "%s: 기록이 비었다" % path
    got = collections.OrderedDict()
    for r in rows:
        if r[3] == "200":
            p = canon(r[2])
            got[p] = got.get(p, 0) + 1
    agents = collections.Counter((r[5] if len(r) > 5 else "-").split("/")[0] for r in rows)
    lines = [
        "%s: 요청 %d · 받음 %d · 없는 쪽 %d | 알맹이 %d / %d · 모델 %d / 18 | 깊은 쪽 %d / %d | 처음 %s · 끝 %s | %s" % (
            path, len(rows), sum(1 for r in rows if r[3] == "200"), sum(1 for r in rows if r[3] == "404"),
            sum(1 for p in CORE if p in got), len(CORE), sum(1 for p in got if p.startswith("/models/")),
            sum(1 for p in DEEP if p in got), len(DEEP), rows[0][0], rows[-1][0],
            " · ".join("%s %d" % kv for kv in sorted(agents.items()))),
    ]
    missing = [p for p in CORE if p not in got]
    if missing:
        lines.append("  못 받은 알맹이 쪽: " + " ".join(missing))
    twice = sum(1 for n in got.values() if n > 1)
    if twice:
        lines.append("  두 번 넘게 받은 쪽: %d" % twice)
    return "\n".join(lines)


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    for path in argv[1:]:
        print(tally(path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
