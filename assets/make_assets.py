#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Draw the images used in the READMEs and the plugin icon. Standard library only.

    python3 assets/make_assets.py

Writes banner.svg, banner.ko.svg, how-it-works.svg, how-it-works.ko.svg into assets/ and icon.png into .claude-plugin/.
The numbers on the receipt come from the benchmark run recorded in bench/results/.
"""
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SANS = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Apple SD Gothic Neo', 'Malgun Gothic', monospace"

TEXT = {
    "en": {
        "aria": "deepdive: your agent says it read the docs. Make it show the receipts.",
        "kicker": "THE ANTI-SKIM SKILL · CLAUDE CODE &amp; CODEX",
        "line1": "Your agent says it read the docs.",
        "line2": "Make it show the receipts.",
        "receipt": "READ RECEIPT",
        "rows": [("sources looked at", "48"), ("dissected · read · skimmed", "18 · 30 · 0"), ("quotes found in originals", "106 / 106"),
                 ("quoted from the back half", "48 / 48"), ("conflicts between sources", "9"), ("parts of my own, labelled", "1 / 14")],
        "foot": "counted by a script, not by the agent",
        "how_aria": "How deepdive works: depth check, say it, look, where from, verify, report",
        "steps": [("0", "Depth check", "one line on every", "request, before work"), ("1–2", "Say it", "what it will open,", "before any tool"),
                  ("3", "Look", "the real thing,", "not a summary"), ("4", "Where from", "each point tied to", "where it was read"),
                  ("5", "Verify", "a second pair of eyes", "re-opens the claims"), ("6", "Report", "seen · not seen · mine;", "a ledger on big jobs")],
        "machine": "someone else can re-open it",
        "human": "said to you in plain words",
    },
    "ko": {
        "aria": "deepdive: 에이전트가 읽었다고 합니다. 읽었다는 증거를 받으세요.",
        "kicker": "겉핥기를 막는 스킬 · CLAUDE CODE &amp; CODEX",
        "line1": "에이전트가 「문서를 읽었습니다」라고 합니다.",
        "line2": "읽었다는 증거를 받으세요.",
        "receipt": "읽음 확인서",
        "rows": [("본 자료", "48"), ("뜯어봄 · 읽음 · 훑음", "18 · 30 · 0"), ("원문에 있는 따온 문장", "106 / 106"),
                 ("뒤쪽 절반에서도 따온 줄", "48 / 48"), ("자료끼리 어긋난 곳", "9"), ("내가 지은 부분(밝힘)", "1 / 14")],
        "foot": "에이전트가 아니라 도구가 센 수",
        "how_aria": "deepdive 가 도는 차례: 깊이 점검, 먼저 말하기, 보기, 어디에서, 확인, 보고",
        "steps": [("0", "깊이 점검", "글마다, 첫 도구 전에", "한 줄"), ("1–2", "먼저 말하기", "열어 볼 것과 낼 것을", "두세 줄로"),
                  ("3", "보기", "요약이 아니라", "실물을 연다"), ("4", "어디에서", "결론마다", "읽은 곳을 단다"),
                  ("5", "확인", "다른 눈이 결론의", "주장을 다시 연다"), ("6", "보고", "본 것 · 못 본 것 ·", "내가 지은 것")],
        "machine": "남이 다시 열어 볼 수 있는 것",
        "human": "사람이 읽는 말로 보이는 것",
    },
}


def banner(t):
    rows = []
    y = 96
    for label, value in t["rows"]:
        rows.append('<text x="28" y="%d" font-size="15">%s</text><text x="412" y="%d" font-size="15" font-weight="700" text-anchor="end">%s</text>' % (y, label, y, value))
        y += 32
    zig = "".join(" l-11 10 -11 -10" for _ in range(20))
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 400" width="1280" height="400" role="img" aria-label="%(aria)s">
<title>%(aria)s</title>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1220"/><stop offset="1" stop-color="#13203b"/></linearGradient></defs>
<rect width="1280" height="400" rx="24" fill="url(#bg)"/>
<g font-family="%(sans)s">
<text x="72" y="112" font-size="19" font-weight="700" fill="#f59e0b" letter-spacing="2.5">%(kicker)s</text>
<text x="66" y="212" font-size="100" font-weight="800" fill="#ffffff" letter-spacing="-2">deepdive</text>
<text x="72" y="268" font-size="28" fill="#cbd5e1">%(line1)s</text>
<text x="72" y="310" font-size="28" font-weight="700" fill="#ffffff">%(line2)s</text>
</g>
<g transform="translate(776 40)">
<path d="M0 8 a8 8 0 0 1 8 -8 H432 a8 8 0 0 1 8 8 V312%(zig)s Z" fill="#f8fafc"/>
<g font-family="%(mono)s" fill="#0f172a">
<text x="28" y="46" font-size="19" font-weight="700" letter-spacing="1">%(receipt)s</text>
<text x="412" y="46" font-size="13" text-anchor="end" fill="#64748b">ledger.py count</text>
<line x1="28" y1="62" x2="412" y2="62" stroke="#0f172a" stroke-width="1.5" stroke-dasharray="4 4"/>
%(rows)s
<line x1="28" y1="%(rule)d" x2="412" y2="%(rule)d" stroke="#0f172a" stroke-width="1.5" stroke-dasharray="4 4"/>
<polyline points="28,%(c1)d 35,%(c2)d 48,%(c3)d" fill="none" stroke="#ea580c" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
<polyline points="40,%(c1)d 47,%(c2)d 60,%(c3)d" fill="none" stroke="#ea580c" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
<text x="72" y="%(foot)d" font-size="14" fill="#334155">%(foottext)s</text>
</g>
</g>
</svg>
""" % {"aria": t["aria"], "sans": SANS, "mono": MONO, "kicker": t["kicker"], "line1": t["line1"], "line2": t["line2"], "zig": zig,
       "receipt": t["receipt"], "rows": "\n".join(rows), "rule": y - 14, "c1": y + 10, "c2": y + 18, "c3": y + 3, "foot": y + 16, "foottext": t["foot"]}


def how(t):
    boxes = []
    x = 30
    for i, (num, name, a, b) in enumerate(t["steps"]):
        machine = i in (3, 4)
        fill, stroke, ink = ("#fff7ed", "#ea580c", "#9a3412") if machine else ("#f8fafc", "#94a3b8", "#0f172a")
        boxes.append('<rect x="%d" y="30" width="190" height="132" rx="14" fill="%s" stroke="%s" stroke-width="2"/>' % (x, fill, stroke))
        boxes.append('<text x="%d" y="62" font-size="15" font-weight="700" fill="%s">%s</text>' % (x + 18, "#ea580c" if machine else "#64748b", num))
        boxes.append('<text x="%d" y="92" font-size="22" font-weight="800" fill="%s">%s</text>' % (x + 18, ink, name))
        boxes.append('<text x="%d" y="120" font-size="14" fill="#334155">%s</text>' % (x + 18, a))
        boxes.append('<text x="%d" y="140" font-size="14" fill="#334155">%s</text>' % (x + 18, b))
        if i < 5:
            boxes.append('<path d="M%d 96 h10 m-5 -5 l5 5 -5 5" fill="none" stroke="#64748b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' % (x + 192))
        x += 206
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 220" width="1280" height="220" role="img" aria-label="%(aria)s">
<title>%(aria)s</title>
<rect width="1280" height="220" rx="20" fill="#ffffff"/>
<g font-family="%(sans)s">
%(boxes)s
<rect x="30" y="184" width="16" height="16" rx="4" fill="#fff7ed" stroke="#ea580c" stroke-width="2"/>
<text x="54" y="197" font-size="14" fill="#334155">%(machine)s</text>
<rect x="330" y="184" width="16" height="16" rx="4" fill="#f8fafc" stroke="#94a3b8" stroke-width="2"/>
<text x="354" y="197" font-size="14" fill="#334155">%(human)s</text>
</g>
</svg>
""" % {"aria": t["how_aria"], "sans": SANS, "boxes": "\n".join(boxes), "machine": t["machine"], "human": t["human"]}


def icon(size=512):
    """A dark rounded square with two orange check marks (a read receipt). Anti-aliased by 3x3 supersampling."""
    def seg_dist(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / float(dx * dx + dy * dy)))
        cx, cy = ax + t * dx, ay + t * dy
        return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5

    s = size / 512.0
    # the first check is whole; the second shows its long stroke and only a stub of the short one, like a read receipt
    marks = [((110, 270), (170, 330)), ((170, 330), (300, 190)), ((252, 294), (288, 330)), ((288, 330), (418, 190))]
    radius, half = 96 * s, 21 * s
    bg, fg = (15, 23, 42), (249, 115, 22)
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            inside = ink = 0
            for sy in (0.17, 0.5, 0.83):
                for sx in (0.17, 0.5, 0.83):
                    px, py = x + sx, y + sy
                    qx = min(px, size - px) - radius
                    qy = min(py, size - py) - radius
                    if qx < 0 and qy < 0 and (qx * qx + qy * qy) ** 0.5 > radius:
                        continue
                    inside += 1
                    if any(seg_dist(px / s, py / s, a[0], a[1], b[0], b[1]) <= half / s for a, b in marks):
                        ink += 1
            alpha = int(round(255 * inside / 9.0))
            mix = ink / float(inside) if inside else 0.0
            row += bytes((int(bg[0] + (fg[0] - bg[0]) * mix), int(bg[1] + (fg[1] - bg[1]) * mix), int(bg[2] + (fg[2] - bg[2]) * mix), alpha))
        rows.append(bytes(row))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")


def main():
    for lang, suffix in (("en", ""), ("ko", ".ko")):
        with open(os.path.join(HERE, "banner%s.svg" % suffix), "w", encoding="utf-8") as f:
            f.write(banner(TEXT[lang]))
        with open(os.path.join(HERE, "how-it-works%s.svg" % suffix), "w", encoding="utf-8") as f:
            f.write(how(TEXT[lang]))
    data = icon()
    for path in (os.path.join(ROOT, ".claude-plugin", "icon.png"), os.path.join(ROOT, "ko", ".claude-plugin", "icon.png"), os.path.join(HERE, "icon.png")):
        with open(path, "wb") as f:
            f.write(data)
    print("wrote 4 svg files and icon.png (%d bytes)" % len(data))


if __name__ == "__main__":
    main()
