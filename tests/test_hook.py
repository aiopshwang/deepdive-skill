# -*- coding: utf-8 -*-
"""요청마다 도는 훅의 시험. 훅을 실제처럼 따로 띄워서, 표준 입력으로 JSON 을 주고 표준 출력을 본다.

한글이 든 글에는 한국어로, 그 밖의 글에는 영어로 답한다. `--lang` 을 주면 그 말로만 답한다.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "hooks", "prompt_check.py")

spec = importlib.util.spec_from_file_location("prompt_check", HOOK)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


def run_hook(stdin_text, *args):
    done = subprocess.run(
        [sys.executable, "-B", HOOK] + list(args), input=stdin_text.encode("utf-8"), capture_output=True, timeout=20
    )
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def ask(prompt, *args):
    return run_hook(json.dumps({"prompt": prompt, "cwd": "/tmp", "session_id": "s"}, ensure_ascii=False), *args)


class HookTest(unittest.TestCase):
    def test_plain_request_gets_the_nudge_only(self):
        code, out, err = ask("이 함수 이름을 바꿔 줘")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("깊이 점검:", out)
        self.assertIn("deepdive 스킬", out)
        self.assertNotIn("기계가 이 글에서 찾은 것", out)

    def test_link_and_quality_word_are_reported(self):
        code, out, _ = ask("https://example.com/gallery 여기서 좀 잘 찾아서 몇 개 골라 줘")
        self.assertEqual(code, 0)
        self.assertIn("링크 1", out)
        self.assertIn("품질 말 「잘」", out)

    def test_paths_are_counted_once_each(self):
        _, out, _ = ask("docs/spec.md 와 ./src/app/main.py, 그리고 docs/spec.md 를 보고 정리해 줘")
        self.assertIn("파일 경로 2", out)

    def test_a_link_is_not_also_counted_as_a_path(self):
        _, out, _ = ask("https://example.com/a/b/c.html 를 읽어 줘")
        self.assertIn("링크 1", out)
        self.assertNotIn("파일 경로", out)

    def test_word_that_only_contains_jal_is_not_a_quality_word(self):
        _, out, _ = ask("이거 잘못된 것 같아. 고쳐 줘")
        self.assertNotIn("품질 말 「", out)  # 안내 글에도 「품질 말」이 있으므로, 찾았다는 꼴로 본다
        _, out, _ = ask("제대로 꼼꼼히 조사해 줘")
        self.assertIn("「제대로」", out)
        self.assertIn("「꼼꼼히」", out)

    def test_english_quality_words_in_a_korean_message(self):
        _, out, _ = ask("이 문서를 thoroughly 하게 봐 줘")
        self.assertIn("품질 말 「thoroughly」", out)

    def test_slash_command_and_fraction_are_not_paths(self):
        _, out, _ = ask("/deepdive 로 해 줘. 3/4 쯤 끝났고 입력/출력은 그대로야")
        self.assertNotIn("파일 경로", out)

    def test_home_and_absolute_paths(self):
        _, out, _ = ask("~/notes 와 /Users/me/dev/app 을 견줘 줘")
        self.assertIn("파일 경로 2", out)

    def test_notice_only_prompt_gets_nothing(self):
        notice = "<task-notification>\n<task-id>a1</task-id>\n<status>completed</status>\n</task-notification>\n"
        code, out, err = ask(notice)
        self.assertEqual((code, out, err), (0, "", ""))

    def test_notice_followed_by_typed_text_is_a_request(self):
        _, out, _ = ask("<system-reminder>x</system-reminder>\n이 폴더 좀 정리해 줘")
        self.assertIn("깊이 점검:", out)

    def test_bad_input_never_blocks(self):
        for stdin_text in ("", "not json", "[1, 2]", json.dumps({"prompt": 3}), json.dumps({"prompt": "   "})):
            code, out, err = run_hook(stdin_text)
            self.assertEqual((code, out, err), (0, "", ""), stdin_text)

    def test_output_stays_short(self):
        # 요청마다 문맥에 들어가는 글이라 짧게 둔다
        # Since 0.2.0 it carries the behaviour itself, so it is longer than a reminder.
        # 0.2.3: it says when deepest applies, as the owner chose, and that an adoption decision is deepest whatever
        # the count (about 75 characters more).
        _, out, _ = ask("https://a.example/x 를 잘 보고 docs/a.md 에 제대로 정리해 줘")
        self.assertLess(len(out), 800)

    def test_signals_match_the_always_on_text(self):
        """훅만 넣고 CLAUDE.md 에 글을 붙이지 않아도, 신호 다섯의 뜻이 그대로 들어가야 한다."""
        with open(os.path.join(ROOT, "always-on.ko.md"), encoding="utf-8") as f:
            text = f.read()
        names = re.findall(r"^\d\. (.+?) — ", text, re.M)
        self.assertEqual(names, ["자료", "개념", "판단", "품질 말", "바탕"])
        for name in names:
            self.assertIn(name + "(", hook.NUDGE["ko"])
        both = ("찾아봐야", "에서 찾거나 만든다", "이름 붙은 개념", "검토 · 비교 · 원인 찾기", "잘 · 제대로 · 꼼꼼히 · 효율적으로", "뒤의 일이 쌓인다")
        for phrase in both:
            self.assertIn(phrase, hook.NUDGE["ko"])
            self.assertIn(phrase, text)

    def test_is_notice(self):
        self.assertTrue(hook.is_notice("<a>1</a>\n<b-c x='1'>2</b-c>\n"))
        self.assertFalse(hook.is_notice("안녕"))
        self.assertFalse(hook.is_notice(""))


class EnglishHookTest(unittest.TestCase):
    """A message without Hangul is answered in English."""

    def test_plain_request_gets_the_english_nudge_only(self):
        code, out, err = ask("rename this function")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("`Depth check:`", out)
        self.assertIn("read the deepdive skill", out)
        self.assertNotIn("Found mechanically", out)
        self.assertNotIn("깊이 점검", out)

    def test_links_paths_and_quality_words_are_reported(self):
        _, out, _ = ask("Please review https://example.com/a and docs/spec.md thoroughly, and do it carefully")
        self.assertIn("Found mechanically in this message: links 1 · file paths 1 · quality words \"thoroughly\" · \"carefully\"", out)

    def test_words_that_only_look_like_quality_words(self):
        _, out, _ = ask("add a property called careless to the model")
        self.assertNotIn("quality words", out.split("\n", 1)[1] if "\n" in out.strip() else "")

    def test_lang_flag_overrides_the_message(self):
        _, out, _ = ask("rename this function", "--lang", "ko")
        self.assertIn("깊이 점검:", out)
        _, out, _ = ask("이 함수 이름을 바꿔 줘", "--lang", "en")
        self.assertIn("`Depth check:`", out)
        _, out, _ = ask("rename this function", "--lang", "xx")  # 모르는 말이면 글을 보고 고른다
        self.assertIn("`Depth check:`", out)
        code, out, err = ask("rename this function", "--lang")  # 값이 빠져도 일을 막지 않는다
        self.assertEqual((code, err), (0, ""))
        self.assertIn("`Depth check:`", out)

    def test_output_stays_short(self):
        # Since 0.2.0 the nudge carries the behaviour itself. About 300 tokens: English needs more characters than Korean for the same.
        # 0.2.3: it says when deepest applies, as the owner chose, and that an adoption decision is deepest whatever
        # the count (about 190 characters more). Still about 400 tokens.
        _, out, _ = ask("Read https://a.example/x properly and write it up carefully in docs/a.md")
        self.assertLess(len(out), 1700)

    def test_signals_match_the_always_on_text(self):
        with open(os.path.join(ROOT, "always-on.md"), encoding="utf-8") as f:
            text = f.read()
        names = re.findall(r"^\d\. (.+?) — ", text, re.M)
        self.assertEqual(names, ["Material", "Concept", "Judgment", "Quality words", "Foundation"])
        for name in names:
            self.assertIn(name + " (", hook.NUDGE["en"])
        both = ("you must find sources", "you are given some to work from", "a named concept, method, standard or tool is being adopted, or used to judge",
                "a review, a comparison, or finding a cause", "properly, thoroughly, carefully, efficiently and the like", "later work will be built on the result")
        for phrase in both:
            self.assertIn(phrase, hook.NUDGE["en"])
            self.assertIn(phrase, text)

    def test_both_editions_ship_the_same_hook(self):
        with open(HOOK, "rb") as a, open(os.path.join(ROOT, "ko", "hooks", "prompt_check.py"), "rb") as b:
            self.assertEqual(a.read(), b.read(), "copy hooks/prompt_check.py over ko/hooks/prompt_check.py")
        for path, flag in (("hooks/hooks.json", False), ("ko/hooks/hooks.json", True)):
            with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                data = json.load(f)
            command = data["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
            self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/prompt_check.py", command)
            self.assertEqual("--lang ko" in command, flag, path)


if __name__ == "__main__":
    unittest.main()
