# -*- coding: utf-8 -*-
"""What the procedure says, held in place across the places that say it.

0.2.0 moved the behaviour itself into the text every message gets (the hook) and the text pasted into
CLAUDE.md / AGENTS.md (always-on), made the ledger file the tool of the largest jobs only, and dropped
five forced rules that outside reviewers flagged (internal notes, 2026-12-08). These tests keep the two
editions and the three places in step, and keep the dropped rules out.
"""
import importlib.util
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

spec = importlib.util.spec_from_file_location("prompt_check", os.path.join(ROOT, "hooks", "prompt_check.py"))
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


SKILL = {"en": ("skills", "deepdive", "SKILL.md"), "ko": ("ko", "skills", "deepdive", "SKILL.md")}
VERIFY = {"en": ("skills", "deepdive", "references", "verify.md"), "ko": ("ko", "skills", "deepdive", "references", "verify.md")}
ALWAYS_ON = {"en": ("always-on.md",), "ko": ("always-on.ko.md",)}

# The rules every message carries, in the words each edition uses.
CARRIED = {
    "ko": (
        "첫 도구를 부르기 전에",  # the line and the short plan come before any work, where the user can see them
        "작게 · 깊게 · 가장 깊게",  # the size is named in the line
        "이어받는다",  # "let's go with that" inherits the signals of the choice it settles
        "두세 줄",  # what will be opened and handed back, before starting
        "기억은 자료가 아니다",
        "정의한 원전",
        "조건을 읽은 곳과 함께",
        "본 것 · 못 본 것 · 내가 지은 것",
    ),
    "en": (
        "efore the first tool call",  # "Before …" opens the hook text, "before …" stands mid-sentence elsewhere
        "light, deep or deepest",
        "inherits",
        "two or three lines",
        "Memory is not a source",
        "where it is defined",
        "with where you read them",
        "what you saw · did not see · made up yourself",
    ),
}

# Forced rules taken out in 0.2.0. Each pushed work up without making it better.
DROPPED = {
    "ko": (
        "달라진 것이 없으면 덜 본 것",  # an early judgment can be right; this invited made-up findings
        "센 뜻을 고른다",  # the requester wants the first result to be faithful, not the most work
        "다 본 뒤에 정한다",  # a working guess that is then tested beats waiting for everything
        "셋에서 일곱 줄",  # a quota of conditions
        "여덟 줄",  # the eight-line plan nobody showed before working
    ),
    "en": (
        "you have not looked enough",
        "choose the strong one",
        "only after you have looked at everything",
        "three to seven lines",
        "eight lines",
    ),
}


class CarriedRulesTest(unittest.TestCase):
    def test_the_hook_carries_the_behaviour_itself(self):
        for lang, phrases in CARRIED.items():
            for phrase in phrases:
                self.assertIn(phrase, hook.NUDGE[lang], (lang, phrase))

    def test_the_always_on_text_carries_the_same_rules(self):
        for lang, phrases in CARRIED.items():
            text = read(*ALWAYS_ON[lang])
            for phrase in phrases:
                self.assertIn(phrase, text, (lang, phrase))

    def test_the_skill_says_the_same(self):
        for lang, phrases in CARRIED.items():
            text = read(*SKILL[lang])
            for phrase in phrases:
                self.assertIn(phrase, text, (lang, phrase))

    def test_a_light_job_does_not_have_to_load_the_skill(self):
        # The hook names when to read the skill instead of sending every signal there.
        # It also says why the skill matters there: the second pair of eyes and the ledger live in it.
        self.assertIn("깊게 · 가장 깊게(볼 것 넷 이상 · 개념 · 바탕)면 그 줄 다음에 deepdive 스킬을 읽는다", hook.NUDGE["ko"])
        self.assertIn("다른 눈의 확인", hook.NUDGE["ko"])
        self.assertIn("Deep or deepest (four or more things to look at, a Concept or a Foundation signal): read the deepdive skill", hook.NUDGE["en"])
        self.assertIn("second pair of eyes", hook.NUDGE["en"])


class DroppedRulesTest(unittest.TestCase):
    def test_dropped_rules_stay_out(self):
        for lang, phrases in DROPPED.items():
            for where in (SKILL[lang], VERIFY[lang], ALWAYS_ON[lang]):
                text = read(*where)
                for phrase in phrases:
                    self.assertNotIn(phrase, text, (lang, "/".join(where), phrase))


class LedgerTest(unittest.TestCase):
    def test_the_ledger_is_for_the_largest_jobs(self):
        ko, en = read(*SKILL["ko"]), read(*SKILL["en"])
        self.assertIn("## 장부를 쓰는 때", ko)
        self.assertIn("## When to keep a ledger", en)
        # Deep leaves receipts in the reply; only Deepest leaves a ledger file by default.
        self.assertIn("| 깊게 | 그 밖의 모든 일 | 답 끝의 영수증", ko)
        self.assertIn("| Deep | everything else | receipts at the end of the reply", en)
        # ten or more things that all need a full look: the list keeps the omissions visible
        self.assertIn("열 개 이상", ko)
        self.assertIn("ten or more", en)


class VerifierBriefTest(unittest.TestCase):
    def test_the_brief_hunts_defects_in_five_steps(self):
        for lang in ("ko", "en"):
            text = read(*VERIFY[lang])
            self.assertIn("Do these five things, in order.", text, lang)
            for step in ("1. Requirements.", "2. Decisive claims.", "3. Conditions.", "4. Words against work.", "5. Play the requester."):
                self.assertIn(step, text, (lang, step))
            # works with or without a ledger
            self.assertIn("What the worker says it opened:", text, lang)

    def test_both_editions_hand_over_the_same_brief(self):
        # Same steps and rules; only the placeholders, the verdict words and the examples follow the edition's language.
        def brief(text):
            return text.split("You are checking someone else's finished work.", 1)[1].split("```", 1)[0]

        ko, en = brief(read(*VERIFY["ko"])), brief(read(*VERIFY["en"]))
        self.assertEqual(len(ko.splitlines()), len(en.splitlines()))
        for a, b in zip(ko.splitlines(), en.splitlines()):
            if not a.startswith("{"):  # the placeholder lines are in each edition's language
                self.assertEqual(a[:12], b[:12])
        self.assertIsNone(re.search(r"[가-힣]", en), "the English brief is all English")


if __name__ == "__main__":
    unittest.main()
