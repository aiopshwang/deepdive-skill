# -*- coding: utf-8 -*-
"""장부를 세는 도구의 시험(한국어 장부). 영어 장부의 시험은 test_ledger_en.py 에 있다. 리포 맨 위에서 `python3 -m unittest discover -s tests -v` 로 돌린다."""
import contextlib
import importlib.util
import io
import os
import re
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True  # 스킬 폴더에 __pycache__ 를 남기지 않는다

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "deepdive")
KO_SKILL = os.path.join(ROOT, "ko", "skills", "deepdive")  # 한국어 판의 글

spec = importlib.util.spec_from_file_location("ledger", os.path.join(SKILL, "scripts", "ledger.py"))
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)


def setUpModule():
    """이 파일의 시험은 한국어 장부를 본다. 도구의 기본 말을 한국어로 둔다."""
    os.environ["DEEPDIVE_LANG"] = "ko"


def tearDownModule():
    os.environ.pop("DEEPDIVE_LANG", None)

GOOD = """# 장부 — 보기

## 볼 것
- [x] S01 | 무엇: libA/retry.py | 계획: 뜯어봄 | 한 것: 뜯어봄 | 증거: 40–88줄 지수 백오프, 상한 30초, 지터 없음 · 끝 함수 `return min(cap, base * 2 ** attempt)` | 얻은 것: 지터 없음
- [x] S02 | 무엇: libB 문서 | 계획: 읽음 | 한 것: 읽음 | 증거: "full jitter is the default since 2.0"
- [x] S03 | 무엇: libB/backoff.py | 계획: 뜯어봄 | 한 것: 읽음 | 증거: 112–140줄 `delay = random.uniform(0, cap)`
- [!] S04 | 무엇: libC 벤치마크 | 계획: 뜯어봄 | 까닭: 저장소가 비공개로 바뀌어 404

## 결과물의 뿌리
- R1 | 부분: 비교표의 지터 줄 | 뿌리: S01, S02, S03
- R2 | 부분: 권고 | 뿌리: 내가 지음

## 미룬 것 · 뺀 것
- libC 의 성능 수치 — 벤치마크를 열 수 없었다
"""

SEEN = "- [x] S01 | 무엇: a.md | 계획: 읽음 | 한 것: 읽음 | 증거: 3장 2절의 표에 기본값 60이 있다\n"
ROOTED = "\n## 결과물의 뿌리\n- R1 | 부분: 결론 | 뿌리: S01\n"


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ledger.main(argv)
    return code, out.getvalue(), err.getvalue()


class CountTest(unittest.TestCase):
    def test_counts_by_depth_and_missed(self):
        r = ledger.analyze(GOOD)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["total"], 4)
        self.assertEqual(r["by_depth"], {"훑음": 0, "읽음": 2, "뜯어봄": 1})
        self.assertEqual(r["missed"], 1)
        self.assertEqual(r["pending"], 0)

    def test_summary_line(self):
        self.assertEqual(
            ledger.summary(ledger.analyze(GOOD)),
            "장부의 수: 볼 것 4 — 뜯어봄 1 · 읽음 2 · 훑음 0 · 못 봄 1 · 아직 0"
            " | 계획보다 얕게 1 | 내가 지은 부분 1 / 2 | 미룬 것 1",
        )

    def test_shallower_than_planned_is_counted_but_is_not_a_problem(self):
        r = ledger.analyze(GOOD)
        self.assertEqual(r["shallower"], 1)
        self.assertEqual(r["problems"], [])

    def test_pending_line_is_a_problem(self):
        r = ledger.analyze("## 볼 것\n- [ ] S01 | 무엇: a.md | 계획: 읽음\n")
        self.assertEqual(r["pending"], 1)
        self.assertTrue(any("S01" in p and "아직" in p for p in r["problems"]))

    def test_evidence_must_give_a_place_to_reopen(self):
        """따온 문장이나 숫자(줄 · 쪽 · 값)가 없으면 남이 다시 열어 맞대 볼 수 없다."""
        rejected = (
            "",
            "확인함",
            "코드 확인함",
            "문서 읽음",
            "ok",
            "실제 화면을 확인했습니다",
            "코드를 끝까지 읽고 구조를 이해했다",
            "화면의 짜임과 분위기를 살펴봤다",
        )
        for evidence in rejected:
            text = "## 볼 것\n- [x] S01 | 무엇: a.md | 계획: 읽음 | 한 것: 읽음 | 증거: %s\n" % evidence
            self.assertTrue(any("증거" in p for p in ledger.analyze(text)["problems"]), evidence)
        accepted = (
            "3장 2절의 표에 기본값 60이 있다",
            "40–88줄: 지수 백오프",
            "「쓰기 뒤 읽기는 같은 세션에서만 보장한다」",
            '"full jitter is the default"',
            "가운데 단만 테두리 2px",
        )
        for evidence in accepted:
            text = "## 볼 것\n- [x] S01 | 무엇: a.md | 계획: 읽음 | 한 것: 읽음 | 증거: %s\n" % evidence
            self.assertFalse(any("증거" in p for p in ledger.analyze(text)["problems"]), evidence)

    def test_many_lines_of_empty_claims_do_not_pass(self):
        """한 일보다 센 말만 적힌 장부가 그대로 통과하면 안 된다."""
        lines = "".join(
            "- [x] S%02d | 무엇: site/%d | 계획: 읽음 | 한 것: 읽음 | 증거: 실제 화면을 확인했습니다\n" % (i, i)
            for i in range(1, 25)
        )
        r = ledger.analyze("## 볼 것\n" + lines + "\n## 결과물의 뿌리\n- R1 | 부분: 결과 | 뿌리: S01, S02\n")
        self.assertEqual(sum(1 for p in r["problems"] if "증거" in p), 24)

    def test_done_line_needs_depth_done(self):
        r = ledger.analyze("## 볼 것\n- [x] S01 | 무엇: a.md | 계획: 읽음 | 증거: 3장 2절의 표에 기본값 60이 있다\n")
        self.assertTrue(any("한 것" in p for p in r["problems"]))

    def test_missed_line_needs_reason(self):
        r = ledger.analyze("## 볼 것\n- [!] S01 | 무엇: a.md | 계획: 읽음\n")
        self.assertTrue(any("까닭" in p for p in r["problems"]))

    def test_unknown_depth_and_duplicate_id(self):
        text = (
            "## 볼 것\n"
            "- [!] S01 | 무엇: a | 계획: 대충 | 까닭: 403\n"
            "- [!] S01 | 무엇: b | 계획: 읽음 | 까닭: 403\n"
        )
        problems = ledger.analyze(text)["problems"]
        self.assertTrue(any("계획한 깊이" in p for p in problems))
        self.assertTrue(any("두 번" in p for p in problems))

    def test_empty_ledger_is_a_problem(self):
        self.assertTrue(any("하나도 없다" in p for p in ledger.analyze("## 볼 것\n")["problems"]))

    def test_conditions(self):
        text = GOOD + (
            "\n## 진짜의 조건\n"
            "- [x] C1 | 조건: 지터가 있다 | 출처: S02 | 어디: 비교표 3행\n"
            "- [ ] C2 | 조건: 상한이 있다 | 출처: S01, S03\n"
        )
        r = ledger.analyze(text)
        self.assertEqual((r["cond_total"], r["cond_met"]), (2, 1))
        self.assertEqual(r["problems"], [])
        self.assertIn("조건 2 가운데 1 채움", ledger.summary(r))

    def test_condition_problems(self):
        text = GOOD + (
            "\n## 진짜의 조건\n"
            "- [x] C1 | 조건: 지터가 있다 | 출처: S04\n"
            "- [ ] C2 | 조건: 상한이 있다\n"
        )
        problems = ledger.analyze(text)["problems"]
        self.assertTrue(any("C1" in p and "S04" in p for p in problems))  # 못 본 줄을 출처로 댔다
        self.assertTrue(any("C1" in p and "어디" in p for p in problems))
        self.assertTrue(any("C2" in p and "출처" in p for p in problems))

    def test_root_pointing_at_unseen_line_is_a_problem(self):
        text = GOOD.replace("뿌리: S01, S02, S03", "뿌리: S04, S09")
        problems = ledger.analyze(text)["problems"]
        self.assertTrue(any("R1" in p and "S04" in p for p in problems))
        self.assertTrue(any("R1" in p and "S09" in p for p in problems))

    def test_part_built_only_on_skimmed_lines_is_a_problem_and_is_counted(self):
        """훑기만 한 자료 위에 지은 부분은, 겉만 보고 지은 것이다."""
        text = (
            "## 볼 것\n"
            "- [x] S01 | 무엇: site/a | 계획: 훑음 | 한 것: 훑음 | 증거: 첫 화면: 3단 표, 단 사이 24px\n"
            "- [x] S02 | 무엇: site/b | 계획: 훑음 | 한 것: 훑음 | 증거: 첫 화면: 검은 바탕, 선 1px\n"
            "- [x] S03 | 무엇: site/c/table.css | 계획: 뜯어봄 | 한 것: 뜯어봄 | 증거: 12–60줄 행 높이 32px\n"
            "\n## 결과물의 뿌리\n"
            "- R1 | 부분: 첫째 안 | 뿌리: S01, S02\n"
            "- R2 | 부분: 둘째 안 | 뿌리: S02, S03\n"
        )
        r = ledger.analyze(text)
        self.assertEqual(r["root_skim"], 1)
        self.assertTrue(any("R1" in p and "훑음" in p for p in r["problems"]))
        self.assertFalse(any("R2" in p for p in r["problems"]))
        self.assertIn("훑기만 한 자료로 지은 부분 1", ledger.summary(r))

    def test_seen_lines_without_any_root_are_a_problem(self):
        r = ledger.analyze("## 볼 것\n" + SEEN)
        self.assertTrue(any("뿌리" in p for p in r["problems"]))
        self.assertEqual(ledger.analyze("## 볼 것\n" + SEEN + ROOTED)["problems"], [])

    def test_deferred_none_counts_zero_and_missing_section_is_omitted(self):
        r = ledger.analyze("## 볼 것\n- [!] S01 | 무엇: a | 계획: 읽음 | 까닭: 403\n\n## 미룬 것 · 뺀 것\n- 없음\n")
        self.assertEqual(r["deferred"], 0)
        r = ledger.analyze("## 볼 것\n- [!] S01 | 무엇: a | 계획: 읽음 | 까닭: 403\n")
        self.assertIsNone(r["deferred"])
        self.assertNotIn("미룬 것", ledger.summary(r))

    def test_lines_inside_a_code_fence_are_still_read(self):
        text = "## 볼 것\n```\n- [!] S01 | 무엇: a | 계획: 읽음 | 까닭: 403\n```\n"
        self.assertEqual(ledger.analyze(text)["total"], 1)

    def test_lines_inside_a_comment_are_ignored(self):
        text = "## 볼 것\n<!-- - [ ] S01 | 무엇: a | 계획: 읽음 -->\n- [!] S02 | 무엇: b | 계획: 읽음 | 까닭: 403\n"
        r = ledger.analyze(text)
        self.assertEqual(r["total"], 1)
        self.assertEqual(r["problems"], [])

    def test_keys_may_be_written_without_spaces(self):
        text = "## 볼 것\n- [x] S01 | 무엇: a.md | 계획: 읽음 | 한것: 읽음 | 증거: 3장 2절의 표에 기본값 60이 있다\n" + ROOTED
        self.assertEqual(ledger.analyze(text)["problems"], [])


class CommandTest(unittest.TestCase):
    def test_init_makes_a_template_that_count_rejects_until_filled(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["init", "재시도 비교", "--dir", tmp])
            self.assertEqual(code, 0)
            path = out.strip()
            self.assertTrue(os.path.isfile(path))
            self.assertEqual(os.path.basename(path), "ledger.md")
            self.assertRegex(os.path.basename(os.path.dirname(path)), r"^\d{8}-재시도-비교$")
            code, out, _ = run(["count", path])
            self.assertEqual(code, 1)
            self.assertIn("하나도 없다", out)
            code, _, err = run(["init", "재시도 비교", "--dir", tmp])  # 덮어쓰지 않는다
            self.assertEqual(code, 1)
            self.assertIn("이미 있다", err)

    def test_count_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, last in (("libA/retry.py", "    return min(cap, base * 2 ** attempt)\n"), ("libB/backoff.py", "    delay = random.uniform(0, cap)\n")):
                os.makedirs(os.path.join(tmp, os.path.dirname(name)), exist_ok=True)
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write("# 앞쪽의 줄\n" * 60 + last)  # 장부가 가리키는 파일이 장부 곁에 있고, 따온 줄은 그 뒤쪽에 있다
            good = os.path.join(tmp, "good.md")
            with open(good, "w", encoding="utf-8") as f:
                f.write(GOOD)
            code, out, _ = run(["count", good])
            self.assertEqual(code, 0)
            self.assertTrue(out.startswith("장부의 수: 볼 것 4"))
            code, _, err = run(["count", os.path.join(tmp, "none.md")])
            self.assertEqual(code, 2)
            self.assertIn("읽지 못했다", err)


class DocTest(unittest.TestCase):
    """글에 적은 수가 도구가 세는 수와 같은지 본다. 글의 수는 손으로 친 것이기 때문이다."""

    def test_reference_example_matches_its_documented_count(self):
        with open(os.path.join(KO_SKILL, "references", "ledger.md"), encoding="utf-8") as f:
            doc = f.read()
        tail = doc.split("## 채운 보기", 1)[1]
        blocks = re.findall(r"```\n(.*?)```", tail, re.S)
        self.assertEqual(len(blocks), 2)
        example, documented = blocks[0], blocks[1].strip()
        r = ledger.analyze(example)
        self.assertEqual(r["problems"], [])
        self.assertEqual(ledger.summary(r), documented)

    def test_reference_table_of_evidence_agrees_with_the_tool(self):
        """글의 「증거다 / 증거가 아니다」 표와 도구의 판정이 같아야 한다."""
        with open(os.path.join(KO_SKILL, "references", "ledger.md"), encoding="utf-8") as f:
            doc = f.read()
        table = doc.split("## 증거로 치는 것과 치지 않는 것", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(r"^\| `(.+?)` \| `(.+?)` \|$", table, re.M)
        self.assertGreaterEqual(len(rows), 4)
        for good, bad in rows:
            self.assertTrue(ledger.is_evidence(good), good)
            self.assertFalse(ledger.is_evidence(bad), bad)


if __name__ == "__main__":
    unittest.main()
