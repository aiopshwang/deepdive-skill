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
        "깊게 · 가장 깊게",  # the size is named in the line
        "이어받는다",  # "let's go with that" inherits the signals of the choice it settles
        "볼 것의 수를 모르면 깊게로 잡는다",  # 0.2.1: a live run started "light until I see how much there is" and never moved up
        "두세 줄",  # what will be opened and handed back, before starting
        "기억은 자료가 아니다",
        "정의한 원전",
        "조건을 읽은 곳과 함께",
        "본 것 · 못 본 것 · 내가 지은 것",
    ),
    "en": (
        "efore the first tool call",  # "Before …" opens the hook text, "before …" stands mid-sentence elsewhere
        "deep or deepest",
        "inherits",
        "If you do not know the count yet, pick deep",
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

    def test_the_size_is_defined_where_it_is_chosen(self):
        # 0.2.1: a live English run called six notes "light". The hook now defines light where the size is picked.
        self.assertIn("작게(볼 것 셋 이하, 개념 · 바탕 없음)", hook.NUDGE["ko"])
        self.assertIn("light (three things to look at or fewer, no Concept or Foundation signal)", hook.NUDGE["en"])

    def test_a_light_job_does_not_have_to_load_the_skill(self):
        # The hook names when to read the skill instead of sending every signal there.
        # It also says why the skill matters there: the second pair of eyes and the ledger live in it.
        self.assertIn("깊게 · 가장 깊게면 그 줄 다음에 deepdive 스킬을 읽는다", hook.NUDGE["ko"])
        self.assertIn("다른 눈의 확인", hook.NUDGE["ko"])
        self.assertIn("Deep or deepest: read the deepdive skill right after that line", hook.NUDGE["en"])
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


class BuildingFromReferencesTest(unittest.TestCase):
    """0.2.1: in a replay of a recorded incident, work "made with references" took colours and fonts by eye from pictures
    and never opened the references' source, although it was within reach. The skill now says to open the inside of the
    references that are used, and that values picked by eye are the worker's own."""

    def test_the_inside_of_a_reference_is_opened(self):
        self.assertIn("본떠 만드는 일이면, 쓰려고 고른 참고처는 안쪽까지 연다", read(*SKILL["ko"]))
        self.assertIn("When the result is modelled on references, open the inside of the ones you use", read(*SKILL["en"]))

    def test_values_picked_by_eye_are_your_own(self):
        self.assertIn("겉에서 눈으로 뽑은 값은 「내가 지음」이다", read(*SKILL["ko"]))
        self.assertIn("A value picked by eye from the surface is `mine`", read(*SKILL["en"]))

    def test_an_unopened_inside_is_reported(self):
        self.assertIn("안쪽을 열지 않은 참고처", read(*SKILL["ko"]))
        self.assertIn("references whose inside you did not open", read(*SKILL["en"]))


class ScreensAndStructureTest(unittest.TestCase):
    """0.2.2: a blind scorer rated the 0.2.1 replay only partly done: it took values from the references' code but not
    their layout or components, and it saw the references as thumbnails, never at full size."""

    def test_thumbnails_are_a_skim(self):
        self.assertIn("화면과 그림은 원래 크기로 연다. 썸네일 · 카드 · 미리보기는 `훑음` 이다", read(*SKILL["ko"]))
        self.assertIn("Open screens and pictures at full size. Thumbnails, cards and previews are a `skim`", read(*SKILL["en"]))

    def test_layout_and_components_not_only_values(self):
        self.assertIn("값(색 · 크기)만이 아니라 배치와 부품(레이아웃 · 컴포넌트의 구조와 코드)까지 가져온다. 값만 가져왔으면 그렇다고 적는다", read(*SKILL["ko"]))
        self.assertIn("Take the layout and the components (their structure and code), not only values such as colours and sizes. If you took only values, say so", read(*SKILL["en"]))


class LedgerAtCountingTest(unittest.TestCase):
    """0.2.1: the ten-or-more rule was never followed in the 24-file eval case, nor in the replay of a job with dozens of
    references. The trigger now sits where the counting happens."""

    def test_the_ledger_is_made_when_the_count_reaches_ten(self):
        self.assertIn("끝까지 볼 것이 열 개 이상이면 이때 장부를 만든다", read(*SKILL["ko"]))
        self.assertIn("If ten or more of them need a full look, create the ledger now", read(*SKILL["en"]))


class DeepestTest(unittest.TestCase):
    """0.2.3: runs that named the foundation signal still picked deep, because the hook never said when deepest applies.
    The owner chose the narrower definition: deciding whether to adopt a new concept or method, or foundation work with
    ten or more things to look at. Every text that picks the size says it in the same words."""

    SAYS = {
        "ko": "새 개념 · 방법을 들일지 정하는 일, 또는 볼 것이 열 개 이상인 바탕 일",
        "en": "deciding whether to adopt a new concept or method, or Foundation work with ten or more things to look at",
    }
    NO_LONGER = {
        "ko": ("바탕이 있거나 새 개념을 들이기로 정하는 일", "「바탕」 신호가 있거나, 새 개념 · 방법을 들이기로 정하는 일", "결과를 뒤의 일의 설계 · 구조 · 기준으로 굳히거나"),
        "en": ("deepest is a Foundation signal", "a Foundation signal, or the decision to adopt", "the result becomes the design, structure or standard of later work"),
    }

    def texts(self, lang):
        spec = importlib.util.spec_from_file_location("prompt_check", os.path.join(ROOT, "hooks", "prompt_check.py"))
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        return (("hook", hook.NUDGE[lang]), ("always-on", read(*ALWAYS_ON[lang])), ("skill", read(*SKILL[lang])))

    def test_every_text_that_picks_the_size_says_when_deepest_applies(self):
        for lang, phrase in self.SAYS.items():
            for where, text in self.texts(lang):
                self.assertIn(phrase, text, (lang, where))

    def test_an_adoption_decision_is_deepest_whatever_the_count(self):
        # green-8: both runs labelled the question "deciding whether to adopt" and still picked deep, after "if you do
        # not know the count, pick deep".
        says = {"ko": "들일지 정하는 일은 볼 것의 수와 상관없이 가장 깊게다", "en": "Deciding whether to adopt a new concept or method is deepest whatever the count"}
        for lang, phrase in says.items():
            for where, text in self.texts(lang):
                self.assertIn(phrase, text, (lang, where))

    def test_the_broad_definition_is_gone(self):
        for lang, phrases in self.NO_LONGER.items():
            for where, text in self.texts(lang):
                for phrase in phrases:
                    self.assertNotIn(phrase, text, (lang, where, phrase))


class VerifierGateTest(unittest.TestCase):
    """0.2.0 evals: the fresh reviewer ran in 3 of 5 deep cases, after the skill was read in all 5. Skipping it now leaves the work unfinished."""

    def test_a_deep_report_without_the_second_pair_of_eyes_is_not_finished(self):
        self.assertIn("깊게 · 가장 깊게에서 다른 눈을 띄우지 않고 쓴 보고는 끝난 것이 아니다", read(*SKILL["ko"]))
        self.assertIn("A Deep or Deepest report written without the second pair of eyes is not finished", read(*SKILL["en"]))

    def test_a_smaller_job_or_an_offer_is_no_reason_to_skip_it(self):
        # 0.2.1 and 0.2.2 sweeps: the reviewer ran in 4 of 5 deep cases each time. Both skips judged the job smaller
        # after the work and turned the check into an offer ("if you want, I will check it").
        self.assertIn("일을 마치고 나서의 「생각보다 작았다」는 까닭이 되지 않는다(크기는 셀 때 한 줄로 고쳐 말해야 바뀐다)", read(*SKILL["ko"]))
        self.assertIn("「원하시면 확인하겠다」고 미루거나 빠졌다고 적는 것은 띄운 것이 아니다", read(*SKILL["ko"]))
        self.assertIn("Finding afterwards that the work was smaller than you thought is no reason (a size changes only when you count, in one line)", read(*SKILL["en"]))
        self.assertIn("Offering to check later if the user wants, or noting that the check is missing, is not calling it", read(*SKILL["en"]))

    def test_the_receipt_names_what_stopped_the_check_not_an_offer(self):
        self.assertIn("띄우지 못했으면 막은 것과 대신 한 것을 적는다. 「원하시면 하겠다」는 까닭이 아니다", read(*SKILL["ko"]))
        self.assertIn("If none ran, name what stopped it and what you did instead. An offer to do it on request is not a reason", read(*SKILL["en"]))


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
