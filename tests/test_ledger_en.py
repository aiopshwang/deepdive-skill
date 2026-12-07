# -*- coding: utf-8 -*-
"""The ledger tool on English ledgers. The Korean ledgers are covered in test_ledger.py and test_sources.py."""
import contextlib
import importlib.util
import io
import os
import re
import string
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "deepdive")
KO_SKILL = os.path.join(ROOT, "ko", "skills", "deepdive")

spec = importlib.util.spec_from_file_location("ledger_en", os.path.join(SKILL, "scripts", "ledger.py"))
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)

ORIGINAL = "The first paragraph sits at the front.\n" + "A middle line that only adds length.\n" * 40 + "The last paragraph sits\nat the very end.\n"

GOOD = """# Ledger — example

## Sources
- [x] S01 | what: libA/retry.py | plan: dissect | done: dissect | evidence: lines 40-88, exponential backoff, cap 30s, no jitter | got: no jitter
- [x] S02 | what: libB docs, Backoff chapter | plan: read | done: read | evidence: "full jitter is the default since 2.0"
- [x] S03 | what: libB/backoff.py | plan: dissect | done: read | evidence: lines 112-140 random.uniform(0, cap)
- [!] S04 | what: libC benchmark repo | plan: dissect | why: the repo went private, 404

## Roots
- R1 | part: the jitter row of the comparison table | root: S01, S02, S03
- R2 | part: the recommendation | root: mine

## Deferred
- libC performance numbers — the benchmark could not be opened
"""

HEAD = "# Ledger — test\n\n## Sources\n"
ROOTED = "\n## Roots\n- R1 | part: conclusion | root: S01\n"


def setUpModule():
    os.environ.pop("DEEPDIVE_LANG", None)


def run(argv, stdin=None):
    out, err = io.StringIO(), io.StringIO()
    old = sys.stdin
    if stdin is not None:
        sys.stdin = io.StringIO(stdin)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ledger.main(argv)
    finally:
        sys.stdin = old
    return code, out.getvalue(), err.getvalue()


class CountTest(unittest.TestCase):
    def test_english_ledger_is_counted_and_reported_in_english(self):
        r = ledger.analyze(GOOD)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["lang"], "en")
        self.assertEqual((r["total"], r["missed"], r["shallower"], r["root_mine"], r["deferred"]), (4, 1, 1, 1, 1))
        self.assertEqual(
            ledger.summary(r),
            "Ledger: 4 sources — 1 dissected · 2 read · 0 skimmed · 1 missed · 0 pending"
            " | shallower than planned 1 | my own parts 1 / 2 | deferred 1",
        )

    def test_the_same_ledger_counts_the_same_in_both_languages(self):
        ko = (GOOD.replace("## Sources", "## 볼 것").replace("## Roots", "## 결과물의 뿌리").replace("## Deferred", "## 미룬 것 · 뺀 것")
              .replace("what:", "무엇:").replace("plan:", "계획:").replace("done:", "한 것:").replace("evidence:", "증거:")
              .replace("got:", "얻은 것:").replace("why:", "까닭:").replace("part:", "부분:").replace("root: mine", "뿌리: 내가 지음").replace("root:", "뿌리:")
              .replace(": dissect", ": 뜯어봄").replace(": read", ": 읽음"))
        a, b = ledger.analyze(GOOD), ledger.analyze(ko)
        self.assertEqual(b["lang"], "ko")
        self.assertEqual(b["problems"], [])
        for k in ("total", "by_depth", "missed", "pending", "shallower", "root_total", "root_mine", "deferred"):
            self.assertEqual(a[k], b[k], k)
        self.assertTrue(ledger.summary(b).startswith("장부의 수: 볼 것 4 — 뜯어봄 1 · 읽음 2"))

    def test_words_of_the_other_language_are_understood(self):
        mixed = HEAD + "- [x] S01 | 무엇: a.md | plan: 읽음 | done: read | evidence: the table in section 3.2 has a default of 60\n" + ROOTED
        r = ledger.analyze(mixed)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["by_depth"]["읽음"], 1)

    def test_flags_are_in_english(self):
        cases = [
            ("- [ ] S01 | what: a.md | plan: read\n", "S01: not looked at yet"),
            ("- [x] S01 | what: a.md | plan: read | evidence: the table in 3.2 says 60\n", "S01: missing `done`"),
            ("- [x] S01 | what: a.md | plan: read | done: read | evidence: I checked it\n", "S01: the evidence gives nothing to re-open"),
            ("- [!] S01 | what: a.md | plan: read\n", "S01: missing `why`"),
            ("- [x] S01 | what: a.md | plan: deeply | done: read | evidence: section 3.2 says 60\n", "S01: missing `plan`"),
            ("- [x] S01 | plan: read | done: read | evidence: section 3.2 says 60\n", "S01: missing `what`"),
        ]
        for line, want in cases:
            r = ledger.analyze(HEAD + line + ROOTED)
            self.assertTrue(any(p.startswith(want) for p in r["problems"]), (want, r["problems"]))
        self.assertIn("No lines under Sources", ledger.analyze("# Ledger\n\n## Sources\n")["problems"])
        r = ledger.analyze(HEAD + "- [x] S01 | what: a.md | plan: read | done: read | evidence: section 3.2 says 60\n")
        self.assertTrue(any(p.startswith("No lines under Roots") for p in r["problems"]))

    def test_roots_conditions_conflicts_and_none(self):
        body = HEAD + ("- [x] S01 | what: a.md | plan: read | done: skim | evidence: the headings list 4 chapters\n"
                       "- [x] S02 | what: b.md | plan: read | done: read | evidence: section 3.2 says 60\n")
        text = body + ("\n## Conditions\n- [x] C1 | condition: has a retry cap | from: S02 | where: section 2 of the report\n- [ ] C2 | condition: has jitter | from: S02\n"
                       "\n## Conflicts\n- default: 30 (S01) vs 60 (S02) | side: S02 | why: the later correction\n- another one\n"
                       "\n## Roots\n- R1 | part: intro | root: S01\n- R2 | part: body | root: S01, S02\n- R3 | part: advice | root: mine\n"
                       "\n## Deferred\n- none\n")
        r = ledger.analyze(text)
        self.assertEqual((r["cond_total"], r["cond_met"], r["clash"], r["root_total"], r["root_mine"], r["root_skim"], r["deferred"]), (2, 1, 2, 3, 1, 1, 0))
        self.assertEqual(len(r["problems"]), 2)
        self.assertTrue(r["problems"][0].startswith("Conflict 2: missing `side`"))
        self.assertTrue(r["problems"][1].startswith("R1: every root is a skim"))
        line = ledger.summary(r)
        for piece in ("shallower than planned 1", "conditions 1 of 2 met", "conflicts 2", "my own parts 1 / 3", "built on skims only 1", "deferred 0"):
            self.assertIn(piece, line)

    def test_language_of_a_ledger(self):
        self.assertEqual(ledger.lang_of("## Sources\n"), "en")
        self.assertEqual(ledger.lang_of("## 볼 것\n"), "ko")
        self.assertEqual(ledger.lang_of("# 장부\n"), "ko")
        self.assertEqual(ledger.lang_of("# notes\n"), "en")
        self.assertEqual(ledger.lang_of("# 메모\n\n## Sources\n"), "en")


class QuoteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        os.makedirs(os.path.join(self.dir, "sources"))
        with open(os.path.join(self.dir, "sources", "S01.txt"), "w", encoding="utf-8") as f:
            f.write(ORIGINAL)

    def check(self, evidence, done="read", origin="sources/S01.txt"):
        line = "- [x] S01 | what: https://docs.example/a | plan: read | original: %s | done: %s | evidence: %s" % (origin, done, evidence)
        return ledger.analyze(HEAD + line + "\n" + ROOTED, self.dir)

    def test_quote_from_the_back_passes(self):
        r = self.check('"The last paragraph sits at the very end."')
        self.assertEqual(r["problems"], [])
        self.assertIn("checked against originals: 1 line — 1 of 1 quotes found · quoted from the back half 1 / 1", ledger.summary(r))

    def test_made_up_quote_and_front_only_quote_are_flagged(self):
        r = self.check('"The last paragraph sits somewhere else."')
        self.assertEqual(len(r["problems"]), 1)
        self.assertTrue(r["problems"][0].startswith("S01: quote not found in the original"))
        r = self.check('"The first paragraph sits at the front."')
        self.assertEqual(len(r["problems"]), 1)
        self.assertTrue(r["problems"][0].startswith("S01: every quote is from the front of the original (the furthest ends at 2%)"), r["problems"])
        self.assertIn("quoted from the back half 0 / 1", ledger.summary(r))

    def test_gap_marks_split_a_quote(self):
        for gap in ("…", "...", "[...]", "[…]"):
            r = self.check('"The first paragraph sits %s at the very end."' % gap)
            self.assertEqual(r["problems"], [], gap)
            self.assertEqual((r["quote_total"], r["quote_ok"]), (2, 2), gap)

    def test_read_line_with_an_original_needs_a_quote(self):
        r = self.check("section 3.2 has a table with a default of 60")
        self.assertEqual(len(r["problems"]), 1)
        self.assertTrue(r["problems"][0].startswith("S01: this line has a saved original"))

    def test_short_original_is_counted_apart(self):
        with open(os.path.join(self.dir, "sources", "S01.txt"), "w", encoding="utf-8") as f:
            f.write("A short page. One line only.\n")
        r = self.check('"A short page. One line only."')
        self.assertEqual(r["problems"], [])
        self.assertIn("1 of 1 quotes found · too short to ask 1", ledger.summary(r))

    def test_url_read_without_original_and_stated_reason(self):
        r = ledger.analyze(HEAD + '- [x] S01 | what: https://docs.example/a | plan: read | done: read | evidence: "The last paragraph sits at the very end."\n' + ROOTED, self.dir)
        self.assertEqual(len(r["problems"]), 1)
        self.assertTrue(r["problems"][0].startswith("S01: marked `read` for a URL, but no original was saved"))
        r = ledger.analyze(HEAD + "- [x] S01 | what: https://design.example/pricing | plan: read | original: none(seen on screen only) | done: read | evidence: 3 columns, only the middle one has a 2px border\n" + ROOTED, self.dir)
        self.assertEqual(r["problems"], [])
        self.assertIn("read without an original 1", ledger.summary(r))

    def test_a_file_on_this_machine_read_without_a_quote_is_flagged(self):
        path = os.path.join(self.dir, "notes.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(ORIGINAL)
        r = ledger.analyze(HEAD + "- [x] S01 | what: %s | plan: read | done: read | evidence: lines 3-5 repeat the middle line\n" % path + ROOTED, self.dir)
        self.assertEqual(len(r["problems"]), 1)
        self.assertTrue(r["problems"][0].startswith("S01: `what` is a file on this machine, so that file is the original."), r["problems"])

    def test_a_file_path_with_no_file_behind_it_is_flagged(self):
        r = ledger.analyze(HEAD + "- [x] S01 | what: gone/notes.md | plan: skim | done: skim | evidence: lines 3-5\n" + ROOTED, self.dir)
        own = [p for p in r["problems"] if p.startswith("S01:")]  # the root line is flagged on its own: S01 is a skim
        self.assertEqual(len(own), 1, r["problems"])
        self.assertTrue(own[0].startswith("S01: `what` looks like a file path, but there is no such file: gone/notes.md."), own)

    def test_missing_original_file(self):
        r = self.check('"The last paragraph sits at the very end."', origin="sources/none.txt")
        self.assertEqual(r["problems"], ["S01: cannot open the original sources/none.txt"])


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        self.real = ledger.download

        def fake(url, timeout=20):
            if "missing" in url:
                raise ledger.urllib.error.HTTPError(url, 404, "Not Found", None, None)
            body = "<html><head><title>Page %s</title></head><body><nav><a href='/b'>b</a></nav><main><p>The first paragraph sits at the front.</p>%s<p>The last paragraph sits at the very end.</p></main></body></html>" % (
                url.rsplit("/", 1)[-1], "<p>A middle paragraph that only adds length.</p>" * 20)
            return url, "text/html; charset=utf-8", body.encode("utf-8")

        ledger.download = fake
        self.addCleanup(setattr, ledger, "download", self.real)

    def init(self, *extra):
        code, out, err = run(["init", "retry comparison", "--dir", self.dir] + list(extra))
        self.assertEqual(code, 0, err)
        return out.strip()

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_init_is_english_by_default_and_korean_on_request(self):
        path = self.init()
        self.assertRegex(os.path.basename(os.path.dirname(path)), r"^\d{8}-retry-comparison$")
        text = self.read(path)
        self.assertIn("# Ledger — retry comparison", text)
        for heading in ("## Request", "## Sources", "## Conditions", "## Conflicts", "## Roots", "## Deferred", "## Verification"):
            self.assertIn(heading, text)
        code, out, _ = run(["count", path])
        self.assertEqual(code, 1)
        self.assertIn("No lines under Sources", out)
        code, _, err = run(["init", "retry comparison", "--dir", self.dir])
        self.assertEqual(code, 1)
        self.assertIn("Already exists", err)
        code, out, _ = run(["init", "다른 일", "--dir", self.dir, "--lang", "ko"])
        self.assertIn("## 볼 것", self.read(out.strip()))

    def test_default_language_follows_the_environment(self):
        os.environ["DEEPDIVE_LANG"] = "ko"
        try:
            code, out, _ = run(["init", "환경", "--dir", self.dir])
            self.assertIn("## 볼 것", self.read(out.strip()))
            code, _, err = run(["count", os.path.join(self.dir, "none.md")])
            self.assertEqual(code, 2)
            self.assertIn("장부를 읽지 못했다", err)
        finally:
            del os.environ["DEEPDIVE_LANG"]
        code, _, err = run(["count", os.path.join(self.dir, "none.md")])
        self.assertIn("Could not read the ledger", err)

    def test_templates_have_the_same_shape_in_both_languages(self):
        for lang in ledger.LANGS:
            text = ledger.TEMPLATE[lang]
            self.assertEqual(text.count("\n## "), 11, lang)
            for which in ledger.SECTION:
                self.assertIsNotNone(ledger.find(ledger.split_sections(text), which), (lang, which))
            self.assertEqual(ledger.lang_of(text), lang)

    def test_fetch_fill_count_on_an_english_ledger(self):
        path = self.init()
        code, out, err = run(["fetch", path, "https://docs.example/a", "https://docs.example/missing"])
        self.assertEqual(code, 1, out + err)
        self.assertIn("S01  saved  ", out)
        self.assertIn("sources/S01.txt  — Page a", out)
        self.assertIn("S02  failed: HTTP 404 — https://docs.example/missing", out)
        self.assertIn("saved 1 · failed 1 · already there 0", out)
        self.assertIn("1 same-site link on the saved pages is not in the ledger yet", out)
        text = self.read(path)
        self.assertIn("- [ ] S01 | what: https://docs.example/a | plan: read | original: sources/S01.txt\n- [ ] S02 | what: https://docs.example/missing | plan: read\n", text)
        code, out, _ = run(["fetch", path, "https://docs.example/b", "--plan", "skim"])
        self.assertIn("- [ ] S03 | what: https://docs.example/b | plan: skim | original: sources/S03.txt", self.read(path))
        self.assertIn("Every same-site link on the saved pages is already in the ledger.", out)

        code, out, _ = run(["fill", path], stdin=(
            'S01 | read | "The last paragraph sits at the very end." | where the page ends\n'
            "# a note line is skipped\n"
            "S02 | missed | 404 from the server\n"
            'S03 | skim | "The first paragraph sits at the front."\n'
            'S09 | read | "x"\nS01 | fully | "The last paragraph"\n'))
        text = self.read(path)
        self.assertIn('- [x] S01 | what: https://docs.example/a | plan: read | original: sources/S01.txt | done: read | evidence: "The last paragraph sits at the very end." | got: where the page ends\n', text)
        self.assertIn("- [!] S02 | what: https://docs.example/missing | plan: read | why: 404 from the server\n", text)
        self.assertIn('- [x] S03 | what: https://docs.example/b | plan: skim | original: sources/S03.txt | done: skim | evidence: "The first paragraph sits at the front."\n', text)
        self.assertEqual(code, 1)
        self.assertIn("Filled 3 lines", out)
        self.assertIn("Not filled — S09: no such id under Sources", out)
        self.assertIn("Not filled — S01: the second column must be one of skim · read · dissect · missed", out)
        self.assertIn("Ledger: 3 sources — 0 dissected · 1 read · 1 skimmed · 1 missed · 0 pending | checked against originals: 2 lines — 2 of 2 quotes found · quoted from the back half 1 / 1", out)
        self.assertIn("Flagged 1:", out)
        self.assertIn("- No lines under Roots.", out)

        text = text.replace("## Deferred", "- R1 | part: summary | root: S01\n\n## Deferred", 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        code, out, _ = run(["count", path])
        self.assertEqual(code, 0, out)
        self.assertEqual(out.strip(), "Ledger: 3 sources — 0 dissected · 1 read · 1 skimmed · 1 missed · 0 pending | checked against originals: 2 lines — 2 of 2 quotes found · quoted from the back half 1 / 1 | my own parts 0 / 1 | deferred 0")

    def test_fill_again_replaces_and_nothing_to_fetch_says_so(self):
        path = self.init()
        code, _, err = run(["fetch", path])
        self.assertEqual(code, 1)
        self.assertIn("Nothing to fetch", err)
        run(["fetch", path, "https://docs.example/a"])
        run(["fill", path], stdin='S01 | read | "a sentence that is not there at all" | wrong\n')
        code, out, _ = run(["fill", path], stdin='S01 | read | "The last paragraph sits at the very end."\n')
        text = self.read(path)
        self.assertEqual(text.count("evidence:"), 2)  # one in the template comment, one on the line
        self.assertNotIn("wrong", text)
        self.assertNotIn("quote not found", out)


class TableTest(unittest.TestCase):
    """The two languages must say the same things."""

    def test_messages_have_the_same_keys_and_the_same_fields(self):
        self.assertEqual(sorted(ledger.MSG["en"]), sorted(ledger.MSG["ko"]))
        for key in ledger.MSG["en"]:
            en, ko = [set(n for _, n, _, _ in string.Formatter().parse(ledger.MSG[lang][key]) if n) for lang in ledger.LANGS]
            self.assertEqual(en - {"sources", "lines_word", "links_word", "are"}, ko, key)  # English also takes singular / plural words

    def test_every_canonical_word_has_an_english_one(self):
        self.assertEqual(sorted(ledger.DEPTH_EN.values()), sorted(ledger.DEPTHS))
        self.assertEqual(sorted(ledger.KEY_OUT["en"]), sorted(ledger.KEY_OUT["ko"]))
        for canonical, english in ledger.KEY_OUT["en"].items():
            self.assertEqual(ledger.canon_key(english), canonical)
            self.assertEqual(ledger.canon_key(ledger.KEY_OUT["ko"][canonical]), canonical)

    def test_both_editions_ship_the_same_tool(self):
        with open(os.path.join(SKILL, "scripts", "ledger.py"), "rb") as a, open(os.path.join(KO_SKILL, "scripts", "ledger.py"), "rb") as b:
            self.assertEqual(a.read(), b.read(), "copy skills/deepdive/scripts/ledger.py over ko/skills/deepdive/scripts/ledger.py")


class DocTest(unittest.TestCase):
    """The numbers written in the docs were typed by hand; hold them against what the tool counts."""

    def read(self, *parts):
        with open(os.path.join(SKILL, *parts), encoding="utf-8") as f:
            return f.read()

    def test_reference_example_matches_its_documented_count(self):
        tail = self.read("references", "ledger.md").split("## A filled-in example", 1)[1]
        blocks = re.findall(r"```\n(.*?)```", tail, re.S)
        self.assertEqual(len(blocks), 2)
        example, documented = blocks[0], blocks[1].strip()
        r = ledger.analyze(example)
        self.assertEqual(r["problems"], [])
        self.assertEqual(ledger.summary(r), documented)

    def test_reference_table_of_evidence_agrees_with_the_tool(self):
        table = self.read("references", "ledger.md").split("## What counts as evidence", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(r"^\| `(.+?)` \| `(.+?)` \|$", table, re.M)
        self.assertGreaterEqual(len(rows), 4)
        for good, bad in rows:
            self.assertTrue(ledger.is_evidence(good), good)
            self.assertFalse(ledger.is_evidence(bad), bad)

    def test_line_formats_in_the_reference_are_accepted(self):
        """Every `- [x] …` / `- R1 …` sample line in the reference must parse into the fields it shows."""
        doc = self.read("references", "ledger.md")
        samples = re.findall(r"^- \[[ x!]\] \w+ \| (.+)$", doc, re.M)
        self.assertGreaterEqual(len(samples), 8)
        known = set(ledger.KEY_EN.values())
        for rest in samples:
            for key in ledger.fields(rest):
                self.assertIn(key, known, rest)

    def test_skill_text_names_what_the_tool_has(self):
        text = self.read("SKILL.md")
        for word in ("ledger.py init", "ledger.py fetch", "ledger.py fill", "ledger.py count", "`skim`", "`read`", "`dissect`", "original: none(reason)", "`mine`", "--lang ko"):
            self.assertIn(word, text)
        front = text.split("---", 2)[1]
        description = re.search(r'^description: "(.*)"$', front, re.M).group(1)
        self.assertLessEqual(len(description), 1024)
        self.assertNotIn("<", description)

    def test_skill_text_stays_clear_of_the_benchmark(self):
        """The skill must not carry words from the benchmark site or from the incidents it was built against."""
        for lang_root in (SKILL, KO_SKILL):
            for top, _, names in os.walk(lang_root):
                for name in names:
                    if not name.endswith((".md", ".yaml")):
                        continue
                    with open(os.path.join(top, name), encoding="utf-8") as f:
                        text = f.read()
                    for word in ("MOP", "마루", "정오표", "errata", "changelog", "온톨로지", "ontology"):
                        self.assertNotIn(word, text, (name, word))


if __name__ == "__main__":
    unittest.main()
