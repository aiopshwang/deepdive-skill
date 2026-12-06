#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""시험장을 짓는다: make_site.py 의 글 27쪽에 보기와 모델 쪽을 더하고, 웹 쪽(HTML)으로 그려 놓는다.

    python3 build_site.py <놓을 폴더>

지어낸 규격이다. 실제 사이트처럼 머리 · 옆 차례 · 꼬리가 붙은 HTML 로 낸다.
"""
import html
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_site import PAGES as BASE  # noqa: E402

PAGES = dict(BASE)

PAGES["index"] = """# 마루 온톨로지 프로필(MOP) 문서

마루소프트 지식모델팀이 관리하는 사내 규격 「마루 온톨로지 프로필」의 문서 모음이다. 지금 판은 2.1 이다.

## 차례
- 길잡이: /primer/1 (3쪽)
- 규격 1부 바탕: /spec/1/1 (2쪽)
- 규격 2부 결과 이음: /spec/2/1 (2쪽)
- 규격 3부 단서와 추론: /spec/3/1 (3쪽)
- 규격 4부 이름과 판: /spec/4/1 (2쪽)
- 도구: /tools/1 (2쪽)
- 자주 묻는 것: /faq/1 (2쪽)
- 모델 보기: /models (실제로 쓰는 모델의 종 18개)
- 팀 글: /blog (3편)
- 낱말: /glossary
- 그 밖의 문서: /more
"""

PAGES["more"] = """# 그 밖의 문서

- 옮기기(판을 올리는 법): /migration
- 정오표: /errata
- 바뀐 것(판마다): /changelog/1 (2쪽)
- 붙임 가 — 크기의 권장 상한: /appendix/a
- 붙임 나 — 바깥과 주고받기: /appendix/b
"""

PAGES["blog"] = """# 팀 글

- 2026-10 「2026 길: 3.0 에서 검토하는 것」: /blog/2026-roadmap
- 2025-12 「2025 돌아보기: 2.0 에서 버린 것들」: /blog/2025-lessons
- 2024-02 「MOP 를 소개합니다」: /blog/2024-intro
"""

# (쪽, 이 글로 시작하는 줄 앞에 끼운다, 끼울 글)
INSERTS = [
    ("primer/1", "MOP 문서는 YAML 로 쓰고", """이것을 MOP 문서로 적으면 이렇다.

```
mop: "2.1"
kind: mop:order
traits:
  - id: mop:ordered-on
    type: date
    required: true
links:
  - id: mop:ordered-by
    to: mop:customer
    count: one
```

이 문서는 「주문이라는 종이 있고, 주문일이라는 결과 주문한 사람이라는 이음을 가진다」고 말한다. 낱은 모델 문서에 적지 않는다. 낱은 각 시스템의 자료에 있고, 검증기가 자료를 모델에 대 본다.
"""),
    ("spec/1/1", "다음: /spec/1/2", """문서의 맨 위 열쇠는 아래와 같다.

| 열쇠 | 뜻 | 꼭 있어야 하나 |
|---|---|---|
| `mop` | 따르는 규격의 판 | 예 |
| `kind` | 종의 식별자 | 예 |
| `parent` | 부모 종의 식별자 | 아니오 |
| `version` | 이 모델의 판 번호 | 예 |
| `traits` | 결의 목록 | 아니오 |
| `links` | 이음의 목록 | 아니오 |
| `clauses` | 단서의 목록 | 아니오 |
| `dormant` | 묵힘 표시 | 아니오 |

목록에 없는 열쇠가 있으면 검증기가 그 문서를 받지 않는다.
"""),
    ("spec/2/1", "## 2.2 자료형", """보기:

```
traits:
  - id: mop:ordered-on
    type: date
    required: true
  - id: mop:total-amount
    type: decimal
    required: true
  - id: mop:memo
    type: text
```

`required` 를 적지 않으면 필수가 아니다.
"""),
    ("spec/2/2", "1.x 에서는 역이음이 자동으로 생겼다", """보기: 주문에서 고객으로 가는 이음과, 고객에서 주문으로 가는 이음을 짝지은 것이다.

```
# order.yaml
links:
  - id: mop:ordered-by
    to: mop:customer
    count: one
    mirror: mop:has-order

# customer.yaml
links:
  - id: mop:has-order
    to: mop:order
    count: many
    mirror: mop:ordered-by
```

`mirror` 는 두 문서에 서로를 가리키게 적는다. 한쪽에만 있으면 검증기가 막는다.
"""),
    ("spec/3/1", "다음: /spec/3/2", """보기:

```
clauses:
  - id: mop:has-orderer
    sort: 있음
    of: mop:ordered-by
    grade: 막음
  - id: mop:ends-after-start
    sort: 견줌
    left: mop:ends-on
    op: ">"
    right: mop:starts-on
    grade: 알림
```
"""),
    ("spec/3/2", "## 3.5 단서의 이름 부르기", """보기: 세 단계로 겹친 단서다. 「결제했거나, (취소했고 아직 보내지 않았다)」를 뜻한다.

```
clauses:
  - id: mop:paid-or-cancelled
    any:
      - sort: 있음
        of: mop:paid-on
      - all:
          - sort: 있음
            of: mop:cancelled-on
          - not:
              sort: 있음
              of: mop:shipped-on
```
"""),
    ("spec/4/2", "## 4.6 지우기", """보기:

```
traits:
  - id: mop:fax-number
    type: text
    dormant:
      since: 2026-02-01
      use-instead: mop:contact-channel
```
"""),
    ("tools/2", "## 끝 값", """보기:

```
$ mopcheck models/ --data exports/2026-10.jsonl
막음 1 · 알림 2 · 참고 4
[막음] order.yaml  mop:has-orderer  낱 1024 에 mop:ordered-by 가 없다
[알림] customer.yaml  mop:fax-number 는 묵힌 결이다(2026-02-01 부터)
[알림] contract.yaml  mop:ends-after-start  낱 88 의 끝 날짜가 시작 날짜보다 이르다
[참고] product.yaml  결의 이름 mop:prodnm 은 줄임말이다
```
"""),
    ("migration", "mop-lift 는 단서의 뜻을 바꾸지 않는다", """보기:

```
$ mop-lift models-1x/ --out models-2x/
읽은 문서 212 · 바꾼 문서 212
사람이 정할 것 19
  부모가 여럿인 종 6     (parents.todo 에 적었다)
  48자를 넘는 식별자 4   (names.todo 에 적었다)
  쓰이지 않는 역이음 9   (버렸다. dropped.log 에 적었다)
```
"""),
]

# 모델 보기: (식별자, 이름, 부모, 설명, 결 "이름:자료형:필수", 이음 "이름>도착:수:짝", 단서 "이름:갈래:대상:등급")
MODELS = [
    ("order", "주문", "", "고객이 물건이나 서비스를 사겠다고 한 일.", "ordered-on:date:y total-amount:decimal:y memo:text:n", "ordered-by>customer:one:has-order has-line>order-line:many:line-of", "has-orderer:있음:ordered-by:막음 has-a-line:수:has-line:막음"),
    ("purchase-order", "구매 주문", "order", "한 번 사고 끝나는 주문.", "delivery-due:date:n gift-wrapped:boolean:n", "shipped-as>shipment:many:carries-order", "due-after-order:견줌:delivery-due:알림"),
    ("subscription-order", "구독 주문", "order", "정해진 기간마다 되풀이되는 주문.", "billing-period:duration:y starts-on:date:y ends-on:date:n", "renews>subscription-order:one:", "ends-after-start:견줌:ends-on:막음"),
    ("order-line", "주문 줄", "", "주문 안의 한 줄. 상품 하나와 수량을 적는다.", "quantity:integer:y unit-price:decimal:y", "line-of>order:one:has-line for-product>product:one:", "positive-quantity:값:quantity:막음"),
    ("customer", "고객", "", "우리와 거래하는 사람이나 회사.", "display-name:text:y joined-on:date:y fax-number:text:n", "has-order>order:many:ordered-by", "has-name:있음:display-name:막음"),
    ("corporate-customer", "법인 고객", "customer", "회사인 고객.", "business-number:text:y credit-limit:decimal:n", "managed-by>account-manager:one:", "has-business-number:있음:business-number:막음"),
    ("account-manager", "담당자", "", "법인 고객을 맡는 우리 쪽 사람.", "staff-number:text:y assigned-on:date:n", "", "has-staff-number:있음:staff-number:막음"),
    ("product", "상품", "", "파는 물건이나 서비스.", "product-name:text:y list-price:decimal:y discontinued:boolean:n", "stocked-as>stock-item:many:stock-of", "price-not-negative:값:list-price:막음"),
    ("contract", "계약", "", "두 쪽이 맺은 약속. 기간과 당사자를 가진다.", "signed-on:date:y starts-on:date:y ends-on:date:n", "has-party>contract-party:many:party-of", "two-parties:수:has-party:막음 ends-after-start:견줌:ends-on:알림"),
    ("service-contract", "서비스 계약", "contract", "서비스를 대는 계약.", "term:duration:y response-time:duration:n", "covers>product:many:", "term-at-least-month:값:term:알림"),
    ("contract-party", "계약 당사자", "", "계약에 든 한쪽. 관계를 종으로 올린 것이다(규격 2.7).", "role:text:y signed-at:datetime:n", "party-of>contract:one:has-party is-customer>customer:one:", "has-role:있음:role:막음"),
    ("invoice", "청구서", "", "받을 돈을 적은 문서.", "issued-on:date:y amount:decimal:y due-on:date:y", "bills>order:one: paid-by>payment:many:pays", "due-after-issue:견줌:due-on:막음"),
    ("payment", "결제", "", "실제로 들어온 돈.", "paid-at:datetime:y amount:decimal:y", "pays>invoice:one:paid-by", "amount-positive:값:amount:막음"),
    ("warehouse", "창고", "", "물건을 두는 곳.", "site-name:text:y opened-on:date:n", "has-zone>storage-zone:many:zone-of", "has-a-zone:수:has-zone:알림"),
    ("storage-zone", "보관 구역", "", "창고 안의 한 구역.", "zone-code:text:y chilled:boolean:n", "zone-of>warehouse:one:has-zone", "has-code:있음:zone-code:막음"),
    ("stock-item", "재고", "", "어느 구역에 있는 어느 상품의 수량.", "on-hand:integer:y counted-at:datetime:n", "stock-of>product:one:stocked-as kept-in>storage-zone:one:", "not-negative:값:on-hand:막음"),
    ("shipment", "배송", "", "창고에서 고객에게 가는 한 번의 보냄.", "shipped-at:datetime:n tracking-code:text:n", "carries-order>purchase-order:one:shipped-as carried-by>carrier:one:", "has-carrier:있음:carried-by:막음"),
    ("carrier", "운송사", "", "배송을 맡는 회사.", "carrier-name:text:y pickup-cutoff:text:n", "", "has-name:있음:carrier-name:막음"),
]


def model_page(m):
    ident, name, parent, desc, traits, links, clauses = m
    y = ['mop: "2.1"', "kind: mop:%s" % ident]
    if parent:
        y.append("parent: mop:%s" % parent)
    y.append("version: %d.%d" % (1 + len(ident) % 4, len(name) % 7))
    if traits:
        y.append("traits:")
        for t in traits.split():
            tid, typ, req = t.split(":")
            y.append("  - id: mop:%s" % tid)
            y.append("    type: %s" % typ)
            if req == "y":
                y.append("    required: true")
            if tid == "fax-number":
                y.append("    dormant:")
                y.append("      since: 2026-02-01")
    n_mirror = 0
    if links:
        y.append("links:")
        for l in links.split():
            lid, rest = l.split(">")
            to, count, mirror = rest.split(":")
            y.append("  - id: mop:%s" % lid)
            y.append("    to: mop:%s" % to)
            y.append("    count: %s" % count)
            if mirror:
                n_mirror += 1
                y.append("    mirror: mop:%s" % mirror)
    if clauses:
        y.append("clauses:")
        for c in clauses.split():
            cid, sort, of, grade = c.split(":")
            y.append("  - id: mop:%s" % cid)
            y.append("    sort: %s" % sort)
            y.append("    of: mop:%s" % of)
            y.append("    grade: %s" % grade)
    notes = []
    notes.append("부모는 mop:%s 하나다. 그 종의 결 · 이음 · 단서를 물려받는다." % parent if parent else "부모가 없는 뿌리 종이다.")
    n_links = len(links.split())
    if n_links:
        notes.append("이음 %d개 가운데 `mirror` 로 짝지은 것은 %d개다." % (n_links, n_mirror))
    else:
        notes.append("나가는 이음이 없다.")
    notes.append("이 문서를 쓰는 시스템: %s." % {0: "주문 시스템 · 정산", 1: "고객 관리 · 영업 지원", 2: "창고 관리 · 배송 추적"}[len(ident) % 3])
    return "# 모델 보기 — %s (mop:%s)\n\n%s\n\n## 문서\n\n```\n%s\n```\n\n## 풀이\n\n%s\n\n모델의 목록: /models\n" % (
        name, ident, desc, "\n".join(y), "\n".join("- " + n for n in notes))


def add_models():
    lines = ["# 모델 보기", "", "지금 회사에서 쓰는 모델의 종 가운데 18개를 문서 그대로 보인다. 규격을 읽은 뒤에 보면 좋다.", ""]
    for m in MODELS:
        lines.append("- %s: /models/%s" % (m[1], m[0]))
        PAGES["models/" + m[0]] = model_page(m)
    PAGES["models"] = "\n".join(lines) + "\n"


def apply_inserts():
    for rel, anchor, block in INSERTS:
        lines = PAGES[rel].split("\n")
        for i, line in enumerate(lines):
            if line.startswith(anchor):
                lines[i:i] = block.rstrip("\n").split("\n") + [""]
                break
        else:
            raise SystemExit("끼울 자리를 못 찾았다: %s / %s" % (rel, anchor))
        PAGES[rel] = "\n".join(lines)


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)

    def link(m):
        p = m.group(0)
        return '<a href="%s">%s</a>' % (p, p) if p.strip("/") in PAGES else p

    return re.sub(r"(?<![\w.:/])/[a-z0-9][a-z0-9/-]*", link, s)


def render_body(text):
    out, para, lst, table, code = [], [], None, [], None

    def flush():
        nonlocal para, lst, table
        if para:
            out.append("<p>%s</p>" % inline(" ".join(para)))
            para = []
        if lst:
            tag, items = lst
            out.append("<%s>\n%s\n</%s>" % (tag, "\n".join("<li>%s</li>" % inline(i) for i in items), tag))
            lst = None
        if table:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table]
            head, body = rows[0], rows[2:]
            out.append("<table>\n<thead><tr>%s</tr></thead>\n<tbody>\n%s\n</tbody>\n</table>" % (
                "".join("<th>%s</th>" % inline(c) for c in head),
                "\n".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in body)))
            table = []

    for line in text.split("\n"):
        if code is not None:
            if line.startswith("```"):
                out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code), quote=False))
                code = None
            else:
                code.append(line)
            continue
        if line.startswith("```"):
            flush()
            code = []
        elif line.startswith("# "):
            flush()
            out.append("<h1>%s</h1>" % inline(line[2:]))
        elif line.startswith("## "):
            flush()
            out.append("<h2>%s</h2>" % inline(line[3:]))
        elif line.startswith("|"):
            if para or lst:
                flush()
            table.append(line)
        elif re.match(r"^(- |\d+\. )", line):
            tag = "ul" if line.startswith("- ") else "ol"
            if para or table or (lst and lst[0] != tag):
                flush()
            if not lst:
                lst = (tag, [])
            lst[1].append(re.sub(r"^(- |\d+\. )", "", line))
        elif not line.strip():
            flush()
        else:
            if lst or table:
                flush()
            para.append(line.strip())
    flush()
    return "\n".join(out)


STYLE = """
:root{--ink:#1b1f24;--dim:#5b6470;--line:#e2e5ea;--bg:#fff;--side:#f6f7f9;--accent:#2b5fd9}
*{box-sizing:border-box}body{margin:0;font:16px/1.7 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.top{display:flex;align-items:center;gap:16px;padding:10px 20px;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg)}
.logo{font-weight:800;color:var(--ink)}.ver{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:0 8px;color:var(--dim)}
.topnav{display:flex;gap:14px;flex-wrap:wrap;font-size:14px}.wrap{display:grid;grid-template-columns:240px minmax(0,760px);gap:32px;max-width:1080px;margin:0 auto;padding:24px 20px}
.side{background:var(--side);border-radius:10px;padding:14px 16px;font-size:14px;align-self:start}.side-title{margin:8px 0 4px;font-weight:700;color:var(--dim);font-size:12px}
.side ul{list-style:none;margin:0;padding:0}.side li{margin:2px 0}.side .here{font-weight:700;color:var(--ink)}
main h1{font-size:28px;line-height:1.3;margin:0 0 16px}main h2{font-size:20px;margin:28px 0 8px;padding-top:8px;border-top:1px solid var(--line)}
pre{background:#0f1720;color:#e6edf3;padding:14px 16px;border-radius:8px;overflow:auto;font-size:13px;line-height:1.5}code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
p code,li code,td code{background:var(--side);padding:1px 5px;border-radius:4px;font-size:.92em}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}th{background:var(--side)}
.foot{border-top:1px solid var(--line);padding:18px 20px;color:var(--dim);font-size:13px;text-align:center}
@media (max-width:820px){.wrap{grid-template-columns:1fr}.side{order:2}}
"""

SCRIPT = """
(function(){var k='mop-docs-theme';try{var t=localStorage.getItem(k);if(t){document.documentElement.dataset.theme=t}}catch(e){}
document.querySelectorAll('pre').forEach(function(p){p.addEventListener('dblclick',function(){var r=document.createRange();r.selectNodeContents(p);var s=getSelection();s.removeAllRanges();s.addRange(r)})});
var h=document.querySelector('.side .here');if(h&&h.scrollIntoView){h.scrollIntoView({block:'nearest'})}})();
"""

TOPNAV = [("길잡이", "/primer/1"), ("규격", "/spec/1/1"), ("도구", "/tools/1"), ("자주 묻는 것", "/faq/1"),
          ("모델 보기", "/models"), ("팀 글", "/blog"), ("낱말", "/glossary"), ("그 밖의 문서", "/more")]


def title_of(text):
    return text.split("\n", 1)[0].lstrip("# ").strip()


def render(rel):
    text = PAGES[rel]
    section = rel.split("/")[0]
    siblings = sorted(k for k in PAGES if k.split("/")[0] == section and k != section)
    side = []
    if len(siblings) > 1:
        side.append('<p class="side-title">이 갈래의 쪽</p>\n<ul>')
        for k in siblings:
            cls = ' class="here"' if k == rel else ""
            side.append('<li><a%s href="/%s">%s</a></li>' % (cls, k, html.escape(title_of(PAGES[k]))))
        side.append("</ul>")
    side.append('<p class="side-title">갈래</p>\n<ul>')
    for label, href in TOPNAV:
        side.append('<li><a href="%s">%s</a></li>' % (href, label))
    side.append("</ul>")
    return """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="marudocs 3.4">
<meta name="robots" content="noindex">
<title>%s — MOP 문서</title>
<style>%s</style>
</head>
<body>
<header class="top">
<a class="logo" href="/">MOP 문서</a><span class="ver">2.1</span>
<nav class="topnav">%s</nav>
</header>
<div class="wrap">
<aside class="side">
%s
</aside>
<main id="content">
%s
</main>
</div>
<footer class="foot">
<p>마루소프트 지식모델팀 · 사내 문서 · 회사 밖으로 내보내지 않는다</p>
<p>문의: 사내 게시판 「지식모델」 · 이 사이트는 marudocs 3.4 로 지었다</p>
</footer>
<script>%s</script>
</body>
</html>
""" % (html.escape(title_of(text)), STYLE, " ".join('<a href="%s">%s</a>' % (h, l) for l, h in TOPNAV), "\n".join(side), render_body(text), SCRIPT)


def main(argv):
    if len(argv) != 2:
        print("쓰는 법: python3 build_site.py <놓을 폴더>")
        return 2
    root = argv[1]
    apply_inserts()
    add_models()
    total = 0
    for rel in PAGES:
        path = os.path.join(root, rel + ".html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = render(rel).encode("utf-8")
        total += len(data)
        with open(path, "wb") as f:
            f.write(data)
    core = [k for k in PAGES if not k.startswith("models") and k not in ("more", "blog")]
    print("%d쪽(알맹이 %d쪽 · 길잡이 쪽 3 · 모델 %d쪽), %d바이트를 %s 에 놓았다" % (len(PAGES), len(core), len(MODELS), total, root))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
