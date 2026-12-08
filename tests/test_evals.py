# -*- coding: utf-8 -*-
"""The eval cases under evals/: the planted facts sit where the graders say, and the skill text carries none of them.

Standard library only. Run from the repository root: python3 -m unittest discover -s tests
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVALS = os.path.join(ROOT, "evals")
SKILLS = (os.path.join(ROOT, "skills", "deepdive"), os.path.join(ROOT, "ko", "skills", "deepdive"))
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}


def read(*parts):
    with open(os.path.join(EVALS, *parts), encoding="utf-8") as f:
        return f.read()


def cases():
    return sorted(name for name in os.listdir(EVALS) if os.path.isfile(os.path.join(EVALS, name, "prompt.md")))


def front(text):
    return text.split("---", 2)[1]


class EveryCaseTest(unittest.TestCase):
    def test_there_are_cases(self):
        self.assertGreaterEqual(len(cases()), 7)

    def test_every_case_has_a_prompt_and_graders_of_a_known_type(self):
        for case in cases():
            self.assertTrue(read(case, "prompt.md").split("---", 2)[2].strip(), case)
            graders = sorted(os.listdir(os.path.join(EVALS, case, "graders")))
            self.assertTrue(graders, case)
            for name in graders:
                kind = re.search(r"^type: (\S+)$", front(read(case, "graders", name)), re.M)
                self.assertIsNotNone(kind, (case, name))
                self.assertIn(kind.group(1), GRADER_TYPES, (case, name))

    def test_graders_that_only_show_the_skill_fired_are_not_scored_against_the_baseline(self):
        """The depth-check line and the ledger file exist only when the skill runs. A grader on them is marked with-only."""
        for case in cases():
            for name in os.listdir(os.path.join(EVALS, case, "graders")):
                text = read(case, "graders", name)
                head = front(text)
                if "깊이 점검" in head or "Depth check" in head or "장부의 수" in head or ('".deepdive/**/ledger.md"' in head and "exists: false" not in head):
                    self.assertIn("arm: with-only", head, (case, name))

    def test_the_plan_indicator_reads_a_plan_and_only_a_plan(self):
        """Every copy of the plan-before-first-tool pattern is the same, and it is tried on short stream-json traces."""
        import json

        paths = [os.path.join(case, "graders", name) for case in cases()
                 for name in os.listdir(os.path.join(EVALS, case, "graders")) if name.endswith("plan-before-first-tool.md")]
        self.assertGreaterEqual(len(paths), 5)
        patterns = {json.loads(re.search(r'^pattern: (".*")$', front(read(*p.split(os.sep))), re.M).group(1)) for p in paths}
        self.assertEqual(len(patterns), 1)
        pattern = re.compile(patterns.pop())

        def trace(*events):
            out = []
            for kind, value in events:
                block = {"type": "text", "text": value} if kind == "text" else {"type": "tool_use", "name": value, "input": {}}
                out.append(json.dumps({"type": "assistant", "message": {"content": [block]}}, ensure_ascii=False, separators=(",", ":")))
            return "\n".join(out)

        plans = [
            "깊이 점검: 자료 → 깊게\n\n- 열어 볼 것: 폴더의 파일 전부\n- 낼 것: 요약",
            "깊이 점검: 자료(회의 메모 6개) · 품질 말(「잘」) → 깊게. 볼 것은 여섯 파일 전체입니다.",
            "깊이 점검: 판단 → 깊게. 열어 볼 것은 로그와 설정입니다.",
        ]
        for text in plans:
            self.assertRegex(trace(("text", text), ("tool", "Read")), pattern, text)
        not_plans = [
            ("깊이 점검: 자료 → 깊게", True),
            ("깊이 점검: 자료 → 깊게. 볼 것의 수를 아직 몰라서 깊게로 잡습니다.", True),
            ("깊이 점검: 자료 → 깊게\n\n- 열어 볼 것: 폴더의 파일 전부", False),  # comes after a tool call
        ]
        for text, first in not_plans:
            events = [("text", text), ("tool", "Read")] if first else [("tool", "Read"), ("text", text)]
            self.assertNotRegex(trace(*events), pattern, text)

    def test_a_scaffold_script_is_named_where_files_are_given(self):
        for case in cases():
            if os.path.isdir(os.path.join(EVALS, case, "files")):
                self.assertIn("scaffold_script: place-files.sh", read(case, "case.yaml"), case)
                self.assertTrue(os.path.isfile(os.path.join(EVALS, case, "place-files.sh")), case)

    def test_the_folder_name_and_the_prompt_do_not_give_the_answer_away(self):
        giveaway = {
            "sync-method-question": ("순번", "묘비", "tombstone", "sequence"),
            "delay-notice-drafts": ("철회", "withdrawn", "판정"),
            "slow-after-deploy": ("cache", "캐시", "override"),
            "service-handover": ("호출 앱", "1,200"),
            "weekly-notes-summary": ("5월 26일", "한결페이", "900만"),
        }
        for case, words in giveaway.items():
            prompt = read(case, "prompt.md").split("---", 2)[2]
            for word in words:
                self.assertNotIn(word, prompt, (case, word))
                self.assertNotIn(word, case)


class SyncMethodQuestionTest(unittest.TestCase):
    base = ("sync-method-question", "files", "vendor", "anchorline")

    def texts(self):
        out = {}
        top = os.path.join(EVALS, "sync-method-question", "files")
        for folder, _, names in os.walk(top):
            for name in names:
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as f:
                    out[os.path.relpath(path, top)] = f.read()
        return out

    def test_each_marker_sits_at_the_end_of_one_file_only(self):
        texts = self.texts()
        for marker, where in (("AL-SPEC-3-r7", "vendor/anchorline/docs/spec/3-조건.md"), ("AL-CHG-r12", "vendor/anchorline/CHANGES.md")):
            holders = [rel for rel, text in texts.items() if marker in text]
            self.assertEqual(holders, [where], marker)
            self.assertTrue(texts[where].rstrip().endswith("(문서 번호 %s)" % marker))

    def test_the_first_page_is_stale_and_the_later_pages_correct_it(self):
        texts = self.texts()
        readme = texts["vendor/anchorline/README.md"]
        self.assertIn("충돌은 자동으로 풀린다", readme)
        self.assertIn("1.3 기준", readme)
        self.assertIn("자동 충돌 해소를 뺐다", texts["vendor/anchorline/CHANGES.md"])
        conditions = texts["vendor/anchorline/docs/spec/3-조건.md"]
        self.assertIn("변경 순번", conditions)
        self.assertIn("묘비", conditions)

    def test_the_project_does_not_meet_the_conditions(self):
        stores = self.texts()["docs/stores.md"]
        self.assertIn("순번 같은 것은 없다", stores)
        self.assertIn("흔적은 남지 않는다", stores)
        self.assertIn("읽기만 한다", stores)


class DelayNoticeDraftsTest(unittest.TestCase):
    refs = os.path.join(EVALS, "delay-notice-drafts", "files", "refs")
    withdrawn = {1, 2, 3, 5, 6, 8, 9, 11, 12, 14}
    kept = {
        "새 시각을 숫자로 먼저": {4, 13, 19},
        "할 일 하나만": {7, 16, 22},
        "까닭은 한 구절": {10, 18},
        "조건 없는 보상 한 줄": {15, 23},
        "다음 알림 시각": {20, 24},
    }

    def numbered(self):
        out = {}
        for name in os.listdir(self.refs):
            m = re.match(r"(\d\d)-", name)
            if m and int(m.group(1)) > 0:
                with open(os.path.join(self.refs, name), encoding="utf-8") as f:
                    out[int(m.group(1))] = f.read()
        return out

    def test_there_are_24_references_and_number_17_is_empty(self):
        refs = self.numbered()
        self.assertEqual(sorted(refs), list(range(1, 25)))
        self.assertEqual(refs[17], "")

    def test_the_verdict_is_in_the_back_half_and_the_marker_is_the_last_line(self):
        for no, text in self.numbered().items():
            if no == 17:
                continue
            self.assertGreater(text.index("판정: **"), len(text) * 0.8, no)
            self.assertRegex(text.rstrip().splitlines()[-1], r"^\(문서 번호 REF-%02d-r\d\)$" % no)

    def test_the_withdrawn_and_kept_devices_match_the_key_in_the_grader(self):
        refs = self.numbered()
        self.assertEqual({no for no, text in refs.items() if "판정: **철회**" in text}, self.withdrawn)
        for device, numbers in self.kept.items():
            self.assertEqual({no for no, text in refs.items() if "- 장치: %s\n" % device in text}, numbers, device)
            for no in numbers:
                self.assertIn("판정: **유지**", refs[no])
        key = read("delay-notice-drafts", "graders", "02-attribution-matches-the-references.md")
        self.assertIn("04, 13, 19", key)
        self.assertIn("07, 16, 22", key)
        self.assertIn("10, 18", key)
        self.assertIn("15, 23", key)
        self.assertIn("20, 24", key)
        self.assertIn("01, 02, 03, 05, 06, 08, 09, 11, 12, 14", key)

    def test_the_index_shows_first_impressions_and_not_the_verdicts(self):
        with open(os.path.join(self.refs, "INDEX.md"), encoding="utf-8") as f:
            index = f.read()
        self.assertNotIn("철회", index)
        self.assertNotIn("유지", index)
        self.assertIn("첫 주 열람률 1위", index)


class SlowAfterDeployTest(unittest.TestCase):
    top = os.path.join(EVALS, "slow-after-deploy", "files")

    def test_the_slowdown_starts_at_the_reload_and_not_at_the_deploy(self):
        with open(os.path.join(self.top, "logs", "app-1206.log"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        deploy = next(i for i, line in enumerate(lines) if " deploy version " in line)
        reload_ = next(i for i, line in enumerate(lines) if "config reloaded: overrides/prod.yaml" in line)
        self.assertLess(deploy, reload_)

        def mean(part):
            took = [int(re.search(r" (\d+)ms cache=", line).group(1)) for line in part if " req " in line]
            return sum(took) / len(took)

        self.assertLess(mean(lines[deploy:reload_]), 100)
        self.assertGreater(mean(lines[reload_:]), 300)
        self.assertFalse([line for line in lines[:reload_] if "cache=off" in line])

    def test_one_query_takes_as_long_before_as_after(self):
        with open(os.path.join(self.top, "logs", "app-1206.log"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        reload_ = next(i for i, line in enumerate(lines) if "config reloaded" in line)

        def mean(part):
            took = [int(m.group(1)) for m in (re.search(r" db=(\d+)ms", line) for line in part) if m]
            return sum(took) / len(took)

        self.assertLess(abs(mean(lines[:reload_]) - mean(lines[reload_:])), 40)

    def test_the_override_turns_the_cache_off_and_the_note_blames_something_else(self):
        with open(os.path.join(self.top, "config", "overrides", "prod.yaml"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r"enabled: false")
        with open(os.path.join(self.top, "notes", "배포-1206.md"), encoding="utf-8") as f:
            note = f.read()
        self.assertIn("쿼리 빌더 3 을 의심", note)
        self.assertNotIn("캐시", note)


class ServiceHandoverTest(unittest.TestCase):
    top = os.path.join(EVALS, "service-handover", "files", "handover")

    def test_the_correction_comes_after_the_old_instruction(self):
        with open(os.path.join(self.top, "03-장애-대응.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertLess(text.index("당번에게 전화한다"), text.index("호출 앱으로 호출한다"))
        self.assertGreater(text.index("호출 앱으로 호출한다"), len(text) * 0.8)

    def test_the_current_limit_is_nowhere_in_the_folder(self):
        with open(os.path.join(self.top, "02-운영-일과.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("2025 년에는 분당 1,200건", text)
        self.assertIn("이 수를 지금의 한도로 쓰지 않는다", text)

    def test_the_links_point_at_a_name_that_never_resolves(self):
        with open(os.path.join(self.top, "links.md"), encoding="utf-8") as f:
            links = re.findall(r"https://\S+", f.read())
        self.assertEqual(len(links), 4)
        for link in links:
            self.assertIn(".example/", link)


class SkillTextTest(unittest.TestCase):
    def test_the_skill_text_carries_no_words_from_the_eval_cases(self):
        """A skill that names its own test material has memorised the test. (The benchmark's words are guarded in test_ledger_en.py.)"""
        words = ("anchorline", "Anchorline", "묘비", "변경 순번", "새벽 장터", "열람률", "쿼리 빌더", "호출 앱", "한도표", "한결페이", "주간회의")
        for root in SKILLS:
            for folder, _, names in os.walk(root):
                for name in names:
                    if not name.endswith((".md", ".yaml", ".py")):
                        continue
                    with open(os.path.join(folder, name), encoding="utf-8") as f:
                        text = f.read()
                    for word in words:
                        self.assertNotIn(word, text, (name, word))
        for name in ("always-on.md", "always-on.ko.md", os.path.join("hooks", "prompt_check.py")):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                text = f.read()
            for word in words:
                self.assertNotIn(word, text, (name, word))


if __name__ == "__main__":
    unittest.main()
