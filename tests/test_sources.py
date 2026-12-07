# -*- coding: utf-8 -*-
"""원문을 받아 두는 것과, 따온 문장을 원문과 맞대는 것의 시험."""
import contextlib
import http.server
import importlib.util
import io
import os
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "deepdive")

spec = importlib.util.spec_from_file_location("ledger_sources", os.path.join(SKILL, "scripts", "ledger.py"))
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)


def setUpModule():
    """이 파일의 시험은 한국어 장부를 본다. 도구의 기본 말을 한국어로 둔다."""
    os.environ["DEEPDIVE_LANG"] = "ko"


def tearDownModule():
    os.environ.pop("DEEPDIVE_LANG", None)

FILLER = "".join("<p>가운데 문단 %d 번이다. 여기에는 따로 볼 것이 없고 길이만 채운다.</p>" % i for i in range(24))
PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>쪽  %(name)s</title><style>p{color:red}</style></head>
<body>
<nav><a href="/a">가</a> <a href="/b">나</a> <a href="https://other.example/x">밖</a> <a href="#top">위</a> <a href="mailto:x@y.z">편지</a></nav>
<main><h1>쪽 %(name)s</h1><p>첫 문단이다. 앞쪽의 말은
여기 있다.</p>%(filler)s<ul><li>하나</li><li>둘</li></ul><pre>열쇠:
  안쪽: 값</pre><p>끝 문단이다. 뒤쪽의 말은 여기 있다.</p><a href="/c">다</a></main>
<footer>꼬리 글</footer><script>var x = "스크립트 안의 글";</script>
</body></html>"""

ORIGINAL = "첫 문단이다. 앞쪽의 말은 여기 있다.\n" + "가운데 줄이다. 길이를 채운다.\n" * 40 + "끝 문단이다. 뒤쪽의 말은\n여기 있다.\n"

HEAD = "# 장부 — 시험\n\n## 볼 것\n"
ROOTED = "\n## 결과물의 뿌리\n- R1 | 부분: 결론 | 뿌리: S01\n"


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ledger.main(argv)
    return code, out.getvalue(), err.getvalue()


def page(name, filler=FILLER):
    return (PAGE % {"name": name, "filler": filler}).encode("utf-8")


class Folder(unittest.TestCase):
    """장부 폴더 하나를 임시로 만든다."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        os.makedirs(os.path.join(self.dir, "sources"))

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, rel, text):
        with open(os.path.join(self.dir, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def check(self, line, extra=""):
        return ledger.analyze(HEAD + line + "\n" + extra + ROOTED, self.dir)


class QuoteTest(Folder):
    def setUp(self):
        Folder.setUp(self)
        self.put("sources/S01.txt", ORIGINAL)

    def line(self, evidence, done="읽음", origin="sources/S01.txt"):
        return "- [x] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 원문: %s | 한 것: %s | 증거: %s" % (origin, done, evidence)

    def test_quote_from_the_back_passes_and_is_counted(self):
        r = self.check(self.line("「끝 문단이다. 뒤쪽의 말은 여기 있다.」"))
        self.assertEqual(r["problems"], [])
        self.assertEqual((r["orig_lines"], r["quote_total"], r["quote_ok"], r["tail_ok"], r["tail_need"]), (1, 1, 1, 1, 1))
        self.assertIn("원문과 맞댄 줄 1 — 따온 곳 1 가운데 1 맞음 · 뒤쪽까지 따온 줄 1 / 1", ledger.summary(r))

    def test_quote_that_is_not_in_the_original_is_flagged(self):
        r = self.check(self.line("「끝 문단이다. 뒤쪽의 말은 저기 있다.」"))
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("따온 문장이 원문에 없다", r["problems"][0])
        self.assertEqual((r["quote_total"], r["quote_ok"], r["tail_ok"]), (1, 0, 0))

    def test_quotes_only_from_the_front_are_flagged(self):
        r = self.check(self.line("「첫 문단이다. 앞쪽의 말은 여기 있다.」"))
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("앞쪽에 있다", r["problems"][0])
        self.assertIn("뒤쪽까지 따온 줄 0 / 1", ledger.summary(r))

    def test_line_breaks_and_spaces_do_not_matter(self):
        r = self.check(self.line("\"끝 문단이다.  뒤쪽의 말은 여기 있다.\""))
        self.assertEqual(r["problems"], [])

    def test_quote_with_a_gap_is_checked_piece_by_piece(self):
        r = self.check(self.line("「첫 문단이다. 앞쪽의 말은 … 뒤쪽의 말은 여기 있다.」"))
        self.assertEqual(r["problems"], [])
        self.assertEqual((r["quote_total"], r["quote_ok"]), (2, 2))
        r = self.check(self.line("「첫 문단이다. 앞쪽의 말은 … 원문에 없는 조각이다」"))
        self.assertEqual(len(r["problems"]), 1)

    def test_read_line_with_an_original_needs_a_quote(self):
        r = self.check(self.line("3장 2절의 표에 기본값 60이 있다"))
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("글자 그대로 하나 이상", r["problems"][0])

    def test_short_names_in_quotes_are_not_checked(self):
        r = self.check(self.line("「내림」이라는 말이 나온다 · 「끝 문단이다. 뒤쪽의 말은 여기 있다.」"))
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["quote_total"], 1)

    def test_skimmed_line_is_not_asked_for_the_back(self):
        r = self.check(self.line("「첫 문단이다. 앞쪽의 말은 여기 있다.」", done="훑음"), "- [x] S02 | 무엇: b.md | 계획: 읽음 | 한 것: 읽음 | 증거: 3장 2절의 표에 기본값 60\n")
        self.assertEqual([p for p in r["problems"] if p.startswith("S01")], [])
        self.assertEqual(r["tail_need"], 0)

    def test_short_original_is_not_asked_for_the_back_but_is_counted(self):
        self.put("sources/S01.txt", "짧은 쪽이다. 한 줄뿐이다.\n")
        r = self.check(self.line("「짧은 쪽이다. 한 줄뿐이다.」"))
        self.assertEqual(r["problems"], [])
        self.assertEqual((r["tail_need"], r["tail_short"]), (0, 1))
        self.assertIn("따온 곳 1 가운데 1 맞음 · 짧아서 뒤쪽을 묻지 않은 줄 1", ledger.summary(r))

    def test_a_page_of_a_few_sentences_is_asked_for_the_back(self):
        """빈칸을 빼고 100자를 넘는 쪽은 짧아도 뒤쪽을 묻는다. 예전 문턱(400자)에서는 건너뛰던 크기다."""
        self.put("sources/S01.txt", "첫 문장은 여기에 있다.\n" + "가운데 문장이 이어진다.\n" * 8 + "끝 문장은 여기에 있다.\n")
        r = self.check(self.line("「첫 문장은 여기에 있다.」"))
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("앞쪽에 있다", r["problems"][0])
        r = self.check(self.line("「끝 문장은 여기에 있다.」"))
        self.assertEqual(r["problems"], [])
        self.assertEqual((r["tail_ok"], r["tail_need"], r["tail_short"]), (1, 1, 0))
        self.assertNotIn("짧아서", ledger.summary(r))

    def test_several_originals_are_read_as_one(self):
        self.put("sources/S01b.txt", "둘째 쪽의 끝이다. 여기까지가 한 자료다.\n")
        r = self.check(self.line("「둘째 쪽의 끝이다. 여기까지가 한 자료다.」", origin="sources/S01.txt, sources/S01b.txt"))
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["tail_ok"], 1)

    def test_missing_original_file_is_flagged(self):
        r = self.check(self.line("「끝 문단이다. 뒤쪽의 말은 여기 있다.」", origin="sources/none.txt"))
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("열 수 없다", r["problems"][0])

    def test_address_read_without_an_original_is_flagged(self):
        r = self.check("- [x] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 한 것: 읽음 | 증거: 「끝 문단이다. 뒤쪽의 말은 여기 있다.」")
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("받아 둔 원문이 없다", r["problems"][0])

    def test_address_only_skimmed_needs_no_original(self):
        r = self.check("- [x] S01 | 무엇: https://docs.example/a | 계획: 훑음 | 한 것: 훑음 | 증거: 검색 결과의 요약 3줄", "- [x] S02 | 무엇: b.md | 계획: 읽음 | 한 것: 읽음 | 증거: 3장 2절의 표에 기본값 60\n" + "\n## 결과물의 뿌리\n- R0 | 부분: 앞 | 뿌리: S02\n")
        self.assertEqual([p for p in r["problems"] if "원문" in p], [])

    def test_no_original_with_a_reason_is_counted_not_flagged(self):
        r = self.check("- [x] S01 | 무엇: https://design.example/pricing | 계획: 읽음 | 원문: 없음(화면으로 봤다) | 한 것: 읽음 | 증거: 표 3단, 가운데 단만 테두리 2px")
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["no_origin"], 1)
        self.assertIn("원문 없이 읽음 1", ledger.summary(r))

    def test_without_a_folder_nothing_is_opened(self):
        r = ledger.analyze(HEAD + self.line("「어디에도 없는 문장이다 정말로」") + "\n" + ROOTED)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["orig_lines"], 0)


class LocalFileTest(Folder):
    """`무엇` 이 이 컴퓨터의 파일이면 그 파일이 원문이다. 받아 둔 원문과 같은 잣대로 맞댄다."""

    def setUp(self):
        Folder.setUp(self)
        self.put("notes.md", ORIGINAL)
        self.path = os.path.join(self.dir, "notes.md")

    def line(self, evidence, done="읽음", what=None):
        return "- [x] S01 | 무엇: %s | 계획: 읽음 | 한 것: %s | 증거: %s" % (self.path if what is None else what, done, evidence)

    def flags(self, r):
        """Only this line's own flags: the shared root line is flagged on its own when S01 is a skim."""
        return [p for p in r["problems"] if p.startswith("S01:")]

    def test_a_quote_that_is_not_in_the_file_is_flagged(self):
        r = self.check(self.line("「원문에 없는 문장을 적었다」"))
        self.assertEqual(len(self.flags(r)), 1)
        self.assertIn("따온 문장이 원문에 없다", self.flags(r)[0])

    def test_read_without_a_quote_is_flagged(self):
        r = self.check(self.line("40–42줄에 가운데 줄이 되풀이된다"))
        self.assertEqual(len(self.flags(r)), 1)
        self.assertIn("글자 그대로 하나 이상", self.flags(r)[0])

    def test_read_with_quotes_only_from_the_front_is_flagged(self):
        r = self.check(self.line("「첫 문단이다. 앞쪽의 말은 여기 있다.」"))
        self.assertEqual(len(self.flags(r)), 1)
        self.assertIn("앞쪽에 있다", self.flags(r)[0])
        self.assertIn("뒤쪽까지 따온 줄 0 / 1", ledger.summary(r))

    def test_read_with_a_quote_from_the_back_passes_and_is_counted(self):
        r = self.check(self.line("「끝 문단이다. 뒤쪽의 말은 여기 있다.」", what="notes.md"))
        self.assertEqual(self.flags(r), [])
        self.assertEqual((r["orig_lines"], r["tail_ok"], r["tail_need"]), (1, 1, 1))

    def test_skim_needs_no_quote(self):
        r = self.check(self.line("40–42줄에 가운데 줄이 되풀이된다", done="훑음"))
        self.assertEqual(self.flags(r), [])

    def test_a_path_with_no_file_behind_it_is_flagged(self):
        gone = os.path.join(self.dir, "gone", "notes.md")
        for what, shown in (("gone/notes.md", "gone/notes.md"), (gone, gone), ("`gone/notes.md`", "gone/notes.md")):
            r = self.check(self.line("40–42줄", done="훑음", what=what))
            self.assertEqual(len(self.flags(r)), 1, what)
            self.assertIn("그런 파일이 없다: " + shown, self.flags(r)[0])

    def test_words_names_addresses_folders_patterns_and_line_ranges_are_not_taken_for_missing_files(self):
        os.makedirs(os.path.join(self.dir, "notes-folder"))
        for what in ("libB 공식 문서 「Backoff」 장", "https://docs.example/a", "notes-folder/", "tests/*.py", "v2.0", "gone.md",
                     "Node.js", "os.path", "net/http", "lodash/fp", "@scope/pkg", "TCP/IP", "github.com/foo/bar", "example.com",
                     "src/gone.md:40-42", "src/gone.md:40–88", "src/gone.md:40~88", "src/gone.md:L40", "src/gone.md:40,88", "src/gone.md#L40-L88"):
            r = self.check(self.line("40–42줄", done="훑음", what=what))
            self.assertEqual(self.flags(r), [], what)

    def test_a_path_in_backticks_is_still_a_path(self):
        r = self.check(self.line("40–42줄에 가운데 줄이 되풀이된다", what="`notes.md`"))
        self.assertEqual(len(self.flags(r)), 1)
        self.assertIn("글자 그대로 하나 이상", self.flags(r)[0])

    def test_a_file_over_five_megabytes_is_read_to_the_end(self):
        self.put("big.log", "가운데 줄이다. 길이를 채운다.\n" * 160000 + "끝 문단이다. 뒤쪽의 말은 여기 있다.\n")
        self.assertGreater(os.path.getsize(os.path.join(self.dir, "big.log")), 5 * 1024 * 1024)
        r = self.check(self.line("「끝 문단이다. 뒤쪽의 말은 여기 있다.」", what="big.log"))
        self.assertEqual(self.flags(r), [])
        self.assertEqual(r["tail_ok"], 1)

    def test_a_path_from_the_home_folder_is_opened(self):
        with mock.patch.dict(os.environ, {"HOME": self.dir}):
            r = self.check(self.line("「끝 문단이다. 뒤쪽의 말은 여기 있다.」", what="~/notes.md"))
        self.assertEqual(self.flags(r), [])
        self.assertEqual(r["tail_ok"], 1)

    def test_a_saved_original_stands_in_for_a_file_that_moved(self):
        self.put("sources/S01.txt", ORIGINAL)
        r = self.check("- [x] S01 | 무엇: gone/notes.md | 계획: 읽음 | 원문: sources/S01.txt | 한 것: 읽음 | 증거: 「끝 문단이다. 뒤쪽의 말은 여기 있다.」")
        self.assertEqual(self.flags(r), [])


class ClashTest(unittest.TestCase):
    BODY = HEAD + "- [x] S01 | 무엇: a.md | 계획: 읽음 | 한 것: 읽음 | 증거: 3장 2절의 표에 기본값 60\n" + ROOTED

    def test_clash_lines_are_counted(self):
        r = ledger.analyze(self.BODY + "\n## 어긋난 곳\n- 기본값: 30(S01) 대 60(S02) | 따른 쪽: S02 | 까닭: 더 뒤에 낸 고침이다\n")
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["clash"], 1)
        self.assertIn("어긋난 곳 1", ledger.summary(r))

    def test_clash_without_a_side_is_flagged(self):
        r = ledger.analyze(self.BODY + "\n## 어긋난 곳\n- 기본값이 두 곳에서 다르다\n")
        self.assertEqual(len(r["problems"]), 1)
        self.assertIn("따른 쪽", r["problems"][0])

    def test_no_clash_is_not_shown(self):
        r = ledger.analyze(self.BODY + "\n## 어긋난 곳\n\n- 없음\n")
        self.assertEqual(r["clash"], 0)
        self.assertNotIn("어긋난 곳", ledger.summary(r))


class PageTest(unittest.TestCase):
    def test_main_is_the_reading_text_and_links_come_from_the_whole_page(self):
        kind, body, title, links = ledger.read_page(page("가"), "text/html; charset=utf-8")
        self.assertEqual(kind, "html")
        self.assertEqual(title, "쪽 가")
        self.assertTrue(body.startswith("쪽 가\n"))
        self.assertIn("첫 문단이다. 앞쪽의 말은 여기 있다.", body)
        self.assertIn("\n하나\n둘\n", body)
        self.assertIn("열쇠:\n  안쪽: 값", body)
        for outside in ("꼬리 글", "스크립트 안의 글", "color:red", "편지"):
            self.assertNotIn(outside, body)
        self.assertEqual(links, ["/a", "/b", "https://other.example/x", "#top", "mailto:x@y.z", "/c"])

    def test_page_without_main_uses_the_whole_body(self):
        kind, body, title, links = ledger.read_page("<html><body><p>몸의 글</p><footer>꼬리 글</footer></body></html>".encode("utf-8"), "text/html")
        self.assertIn("몸의 글", body)
        self.assertIn("꼬리 글", body)

    def test_table_cells_are_split_by_tabs(self):
        kind, body, title, links = ledger.read_page("<html><body><table><tr><th>이름</th><th>값</th></tr><tr><td>상한</td><td>30</td></tr></table></body></html>".encode("utf-8"), "text/html")
        self.assertIn("\t이름\t값\n\t상한\t30", body)

    def test_plain_text_and_binary(self):
        self.assertEqual(ledger.read_page("# 글\r\n본문\r\n".encode("utf-8"), "text/markdown")[:2], ("text", "# 글\n본문\n"))
        self.assertEqual(ledger.read_page(b"%PDF-1.7\x00\x01\x02", "application/pdf")[0], "binary")

    def test_charset_named_in_the_page(self):
        data = "<html><head><meta charset=\"euc-kr\"></head><body><p>한글 글자</p></body></html>".encode("euc-kr")
        self.assertIn("한글 글자", ledger.read_page(data, "text/html")[1])


class FetchTest(Folder):
    def setUp(self):
        Folder.setUp(self)
        os.rmdir(os.path.join(self.dir, "sources"))
        code, out, err = run(["init", "시험", "--dir", self.dir])
        self.ledger = out.strip()
        self.folder = os.path.dirname(self.ledger)
        self.calls = []
        self.real = ledger.download

        def fake(url, timeout=20):
            self.calls.append(url)
            if "missing" in url:
                raise ledger.urllib.error.HTTPError(url, 404, "Not Found", None, None)
            return url, "text/html; charset=utf-8", page(url.rsplit("/", 1)[-1] or "첫")

        ledger.download = fake

    def tearDown(self):
        ledger.download = self.real
        Folder.tearDown(self)

    def text(self):
        with open(self.ledger, encoding="utf-8") as f:
            return f.read()

    def test_fetch_saves_originals_and_adds_lines(self):
        before = self.text()
        code, out, err = run(["fetch", self.ledger, "https://docs.example/", "https://docs.example/guide"])
        self.assertEqual(code, 0, out + err)
        after = self.text()
        self.assertIn("- [ ] S01 | 무엇: https://docs.example/ | 계획: 읽음 | 원문: sources/S01.txt\n- [ ] S02 | 무엇: https://docs.example/guide | 계획: 읽음 | 원문: sources/S02.txt\n", after)
        at = after.index("- [ ] S01 | 무엇: https://docs.example/")
        self.assertLess(at, after.index("## 진짜의 조건"))
        self.assertGreater(at, after.index("한꺼번에 넘겨 채운다. -->"))
        self.assertEqual(after.replace("\n- [ ] S01 | 무엇: https://docs.example/ | 계획: 읽음 | 원문: sources/S01.txt\n- [ ] S02 | 무엇: https://docs.example/guide | 계획: 읽음 | 원문: sources/S02.txt\n", ""), before)
        for name in ("S01.html", "S01.txt", "S02.html", "S02.txt", "links.txt"):
            self.assertTrue(os.path.isfile(os.path.join(self.folder, "sources", name)), name)
        with open(os.path.join(self.folder, "sources", "S02.txt"), encoding="utf-8") as f:
            self.assertIn("끝 문단이다. 뒤쪽의 말은 여기 있다.", f.read())
        with open(os.path.join(self.folder, "sources", "links.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read().split(), ["https://docs.example/a", "https://docs.example/b", "https://docs.example/c"])
        self.assertIn("아직 장부에 없는 같은 곳의 주소 3개", out)
        self.assertNotIn("other.example", out)

    def test_fetch_follows_the_list_until_nothing_is_left(self):
        run(["fetch", self.ledger, "https://docs.example/"])
        links = os.path.join(self.folder, "sources", "links.txt")
        code, out, err = run(["fetch", self.ledger, "--list", links])
        self.assertEqual(code, 0, out + err)
        self.assertIn("받은 것 3 · 못 받은 것 0 · 이미 있던 것 0", out)
        self.assertIn("모두 장부에 있다", out)
        self.assertIn("- [ ] S04 | 무엇: https://docs.example/c | 계획: 읽음 | 원문: sources/S04.txt", self.text())

    def test_fetch_without_addresses_fills_planned_lines(self):
        text = self.text().replace("## 진짜의 조건", "- [ ] S01 | 무엇: https://docs.example/a | 계획: 훑음\n- [x] S02 | 무엇: notes.md | 계획: 읽음 | 한 것: 읽음 | 증거: 3장 2절의 표에 기본값 60\n\n## 진짜의 조건", 1)
        with open(self.ledger, "w", encoding="utf-8") as f:
            f.write(text)
        code, out, err = run(["fetch", self.ledger])
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.calls, ["https://docs.example/a"])
        self.assertIn("- [ ] S01 | 무엇: https://docs.example/a | 계획: 훑음 | 원문: sources/S01.txt\n", self.text())
        code, out, err = run(["fetch", self.ledger, "https://docs.example/b", "--plan", "뜯어봄"])
        self.assertIn("- [ ] S03 | 무엇: https://docs.example/b | 계획: 뜯어봄 | 원문: sources/S03.txt", self.text())

    def test_fetch_does_not_fetch_twice(self):
        run(["fetch", self.ledger, "https://docs.example/a"])
        code, out, err = run(["fetch", self.ledger, "https://docs.example/a", "https://docs.example/a/", "https://docs.example/a#part"])
        self.assertEqual(self.calls, ["https://docs.example/a"])
        self.assertIn("이미 있던 것 1", out)
        self.assertEqual(self.text().count("| 무엇: https://docs.example/a"), 1)

    def test_failed_fetch_leaves_a_pending_line(self):
        code, out, err = run(["fetch", self.ledger, "https://docs.example/missing", "ftp://docs.example/x"])
        self.assertEqual(code, 1)
        self.assertIn("받지 못했다: HTTP 404", out)
        self.assertIn("http(s) 주소가 아니다", out)
        self.assertIn("- [ ] S01 | 무엇: https://docs.example/missing | 계획: 읽음\n", self.text())
        self.assertNotIn("ftp://", self.text())
        r = ledger.analyze(self.text(), self.folder)
        self.assertEqual(r["pending"], 1)

    def test_nothing_to_fetch_says_so(self):
        code, out, err = run(["fetch", self.ledger])
        self.assertEqual(code, 1)
        self.assertIn("받을 주소가 없다", err)

    def test_fetched_line_filled_with_a_true_quote_counts_clean(self):
        run(["fetch", self.ledger, "https://docs.example/a"])
        text = self.text().replace("- [ ] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 원문: sources/S01.txt", "- [x] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 원문: sources/S01.txt | 한 것: 읽음 | 증거: 「끝 문단이다. 뒤쪽의 말은 여기 있다.」 | 얻은 것: 끝 문단")
        text = text.replace("## 미룬 것", "- R1 | 부분: 결론 | 뿌리: S01\n\n## 미룬 것", 1)
        with open(self.ledger, "w", encoding="utf-8") as f:
            f.write(text)
        code, out, err = run(["count", self.ledger])
        self.assertEqual(code, 0, out)
        self.assertEqual(out.strip(), "장부의 수: 볼 것 1 — 뜯어봄 0 · 읽음 1 · 훑음 0 · 못 봄 0 · 아직 0 | 원문과 맞댄 줄 1 — 따온 곳 1 가운데 1 맞음 · 뒤쪽까지 따온 줄 1 / 1 | 내가 지은 부분 0 / 1 | 미룬 것 0")


class FillTest(Folder):
    """줄 여럿을 한 번에 채운다."""

    def setUp(self):
        Folder.setUp(self)
        self.put("sources/S01.txt", ORIGINAL)
        self.put("sources/S02.txt", ORIGINAL)
        self.ledger = os.path.join(self.dir, "ledger.md")
        self.put("ledger.md", HEAD + "\n<!-- 보기\n     - [ ] S01 | 무엇: 보기 | 계획: 읽음 -->\n\n"
                 "- [ ] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 원문: sources/S01.txt\n"
                 "- [ ] S02 | 무엇: https://docs.example/b | 계획: 읽음 | 원문: sources/S02.txt\n"
                 "- [ ] S03 | 무엇: https://docs.example/c | 계획: 읽음\n" + ROOTED)
        self.notes = os.path.join(self.dir, "notes.txt")

    def fill(self, notes):
        with open(self.notes, "w", encoding="utf-8") as f:
            f.write(notes)
        code, out, err = run(["fill", self.ledger, self.notes])
        with open(self.ledger, encoding="utf-8") as f:
            return code, out, f.read()

    def test_fill_marks_lines_and_counts(self):
        code, out, text = self.fill("S01 | 읽음 | 「끝 문단이다. 뒤쪽의 말은 여기 있다.」 | 끝 문단의 말\n"
                                    "# 덧붙인 말은 건너뛴다\n"
                                    "S02 | 훑음 | 「첫 문단이다. 앞쪽의 말은 여기 있다.」\n"
                                    "S03 | 못 봄 | 404 가 난다\n")
        self.assertEqual(code, 0, out)
        self.assertIn("- [x] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 원문: sources/S01.txt | 한 것: 읽음 | 증거: 「끝 문단이다. 뒤쪽의 말은 여기 있다.」 | 얻은 것: 끝 문단의 말\n", text)
        self.assertIn("- [x] S02 | 무엇: https://docs.example/b | 계획: 읽음 | 원문: sources/S02.txt | 한 것: 훑음 | 증거: 「첫 문단이다. 앞쪽의 말은 여기 있다.」\n", text)
        self.assertIn("- [!] S03 | 무엇: https://docs.example/c | 계획: 읽음 | 까닭: 404 가 난다\n", text)
        self.assertIn("     - [ ] S01 | 무엇: 보기 | 계획: 읽음 -->", text)
        self.assertIn("채운 줄 3", out)
        self.assertIn("장부의 수: 볼 것 3 — 뜯어봄 0 · 읽음 1 · 훑음 1 · 못 봄 1 · 아직 0 | 계획보다 얕게 1 | 원문과 맞댄 줄 2 — 따온 곳 2 가운데 2 맞음 · 뒤쪽까지 따온 줄 1 / 1", out)

    def test_fill_again_replaces_what_was_filled(self):
        self.fill("S01 | 읽음 | 「원문에 없는 문장을 적었다」 | 틀린 것\n")
        code, out, text = self.fill("S01 | 읽음 | 「끝 문단이다. 뒤쪽의 말은 여기 있다.」\n")
        self.assertEqual(text.count("증거:"), 1)
        self.assertNotIn("틀린 것", text)
        self.assertNotIn("따온 문장이 원문에 없다", out)

    def test_fill_shows_what_the_count_flags(self):
        code, out, text = self.fill("S01 | 읽음 | 「첫 문단이다. 앞쪽의 말은 여기 있다.」\n")
        self.assertEqual(code, 1)
        self.assertIn("S01: 따온 곳이 모두 원문의 앞쪽에 있다", out)
        self.assertIn("S02: 아직 안 봤다", out)

    def test_fill_reports_lines_it_cannot_use(self):
        code, out, text = self.fill("S09 | 읽음 | 「끝 문단이다. 뒤쪽의 말은 여기 있다.」\nS01 | 다 봄 | 「끝 문단이다.」\nS02 | 읽음\n")
        self.assertEqual(code, 1)
        self.assertIn("S09: 장부의 「볼 것」에 없는 번호다", out)
        self.assertIn("S01: 둘째 칸에는", out)
        self.assertIn("S02: 셋째 칸", out)
        self.assertIn("채운 줄 0", out)
        self.assertIn("- [ ] S01 | 무엇: https://docs.example/a | 계획: 읽음 | 원문: sources/S01.txt\n", text)


class RealFetchTest(Folder):
    """진짜로 이 컴퓨터 안의 주소에서 받아 본다. 주소를 열 수 없는 곳에서는 건너뛴다."""

    def test_fetch_from_a_local_server(self):
        body = page("진짜")

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200 if self.path == "/doc" else 404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        try:
            server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        except OSError as e:
            self.skipTest("이 컴퓨터 안의 주소를 열 수 없다: %s" % e)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            os.rmdir(os.path.join(self.dir, "sources"))
            code, out, err = run(["init", "진짜", "--dir", self.dir])
            path = out.strip()
            base = "http://127.0.0.1:%d" % server.server_address[1]
            code, out, err = run(["fetch", path, base + "/doc", base + "/none"])
            self.assertEqual(code, 1, out + err)
            self.assertIn("S01  받음", out)
            self.assertIn("S02  받지 못했다: HTTP 404", out)
            with open(os.path.join(os.path.dirname(path), "sources", "S01.txt"), encoding="utf-8") as f:
                self.assertIn("끝 문단이다. 뒤쪽의 말은 여기 있다.", f.read())
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
