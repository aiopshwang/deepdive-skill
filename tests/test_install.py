# -*- coding: utf-8 -*-
"""까는 스크립트의 시험. 진짜 설정 폴더는 건드리지 않고, 임시 폴더를 설정 폴더인 것처럼 넘긴다."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("install", os.path.join(ROOT, "install.py"))
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


def setUpModule():
    """이 파일의 시험은 한국어판을 깔고 한국어 안내를 본다. 영어판의 시험은 test_install_en.py 에 있다."""
    os.environ["DEEPDIVE_LANG"] = "ko"


def tearDownModule():
    os.environ.pop("DEEPDIVE_LANG", None)

# 다른 도구가 이미 UserPromptSubmit 훅을 쓰고 있는 설정
HARNESS_LIKE = {
    "autoMemoryEnabled": False,
    "hooks": {
        "UserPromptSubmit": [
            {"hooks": [{"type": "command", "timeout": 10, "command": "/opt/homebrew/bin/python3 /x/other-harness/hooks/user_prompt.py"}]}
        ],
        "Stop": [{"hooks": [{"type": "command", "timeout": 10, "command": "/opt/homebrew/bin/python3 /x/other-harness/hooks/stop.py"}]}],
    },
}

# 앞 판(0.1.0)이 넣은 꼴의 훅: 그 뒤 옮겨진 클론을 가리킨다
EARLIER = {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "/usr/bin/python3 /old/place/deepdive-skill/hooks/prompt_check.py --lang ko", "timeout": 5}]}]}}


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = os.path.join(self.tmp.name, "claude")
        self.codex = os.path.join(self.tmp.name, "codex")
        os.makedirs(self.claude)
        os.makedirs(self.codex)
        self.env = {"HOME": self.tmp.name, "CLAUDE_CONFIG_DIR": self.claude, "CODEX_HOME": self.codex}
        self.lines = []

    def run_main(self, *argv, env=None):
        self.lines = []
        return install.main(list(argv), env=self.env if env is None else env, out=self.lines.append)

    def skill(self, base):
        return os.path.join(base, "skills", "deepdive")

    def assert_linked(self, dst):
        self.assertTrue(os.path.isdir(dst))
        self.assertFalse(os.path.islink(dst))  # 폴더는 진짜이고, 안의 것이 링크다
        self.assertTrue(os.path.islink(os.path.join(dst, "SKILL.md")))
        self.assertTrue(os.path.samefile(os.path.join(dst, "SKILL.md"), os.path.join(install.SOURCES["ko"], "SKILL.md")))
        self.assertTrue(os.path.isfile(os.path.join(dst, "scripts", "ledger.py")))
        self.assertFalse(os.path.lexists(os.path.join(dst, "evals")))

    def test_links_into_both_tools_and_does_not_touch_instruction_files(self):
        self.assertEqual(self.run_main(), 0)
        for base in (self.claude, self.codex):
            self.assert_linked(self.skill(base))
        self.assertFalse(os.path.exists(os.path.join(self.claude, "CLAUDE.md")))
        self.assertFalse(os.path.exists(os.path.join(self.codex, "AGENTS.md")))
        self.assertFalse(os.path.exists(os.path.join(self.claude, "settings.json")))  # --hook 없이는 설정을 건드리지 않는다
        text = "\n".join(self.lines)
        self.assertIn(os.path.join(self.claude, "CLAUDE.md"), text)  # 붙일 곳을 알려 준다
        self.assertIn(os.path.join(self.codex, "AGENTS.md"), text)
        self.assertIn("always-on.ko.md", text)

    def test_installed_skill_never_shows_the_answers(self):
        """시험 문제(정답이 든 evals)는 리포의 맨 위에 따로 있고, 스킬 폴더에도 깐 자리에도 없다."""
        self.assertTrue(os.path.isdir(os.path.join(ROOT, "evals")))
        for source in install.SOURCES.values():
            self.assertFalse(os.path.lexists(os.path.join(source, "evals")), source)
        self.assertEqual(self.run_main(), 0)
        self.assertFalse(os.path.lexists(os.path.join(self.skill(self.claude), "evals")))
        self.assertEqual(self.run_main("--copy"), 0)
        self.assertFalse(os.path.lexists(os.path.join(self.skill(self.codex), "evals")))

    def test_second_run_changes_nothing(self):
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.run_main(), 0)
        self.assertTrue(any("이미 놓여 있다" in line for line in self.lines))

    def test_a_changed_placement_is_redone(self):
        self.assertEqual(self.run_main(), 0)
        stray = os.path.join(self.skill(self.claude), "stray.txt")
        with open(stray, "w", encoding="utf-8") as f:
            f.write("x")
        self.assertEqual(self.run_main(), 0)
        self.assertFalse(os.path.exists(stray))
        self.assert_linked(self.skill(self.claude))

    def test_old_whole_folder_link_is_replaced(self):
        """앞 판은 폴더째 링크로 놓았다(그 링크로는 시험 문제까지 보였다). 다시 돌리면 새 꼴로 바뀐다."""
        dst = self.skill(self.claude)
        os.makedirs(os.path.dirname(dst))
        os.symlink(install.SOURCES["ko"], dst)
        self.assertEqual(self.run_main(), 0)
        self.assert_linked(dst)

    def test_missing_tool_is_skipped(self):
        env = dict(self.env, CODEX_HOME=os.path.join(self.tmp.name, "no-codex"))
        self.assertEqual(self.run_main(env=env), 0)
        self.assert_linked(self.skill(self.claude))
        self.assertTrue(any("Codex" in line and "건너뛴다" in line for line in self.lines))
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "no-codex")))

    def test_refuses_to_replace_something_else(self):
        os.makedirs(self.skill(self.claude))
        with open(os.path.join(self.skill(self.claude), "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("남의 것")
        self.assertEqual(self.run_main(), 1)
        with open(os.path.join(self.skill(self.claude), "SKILL.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "남의 것")
        self.assertTrue(any("손대지 않았다" in line for line in self.lines))

    def test_copy_leaves_out_tests_and_can_be_refreshed(self):
        self.assertEqual(self.run_main("--copy"), 0)
        dst = self.skill(self.codex)
        self.assertFalse(os.path.islink(os.path.join(dst, "SKILL.md")))
        self.assertTrue(os.path.isfile(os.path.join(dst, "scripts", "ledger.py")))
        self.assertFalse(os.path.exists(os.path.join(dst, "evals")))
        os.remove(os.path.join(dst, "SKILL.md"))  # 낡은 복사본이라고 치고
        self.assertEqual(self.run_main("--copy"), 0)
        self.assertTrue(os.path.isfile(os.path.join(dst, "SKILL.md")))

    def test_dry_run_changes_nothing(self):
        self.assertEqual(self.run_main("--dry-run"), 0)
        self.assertFalse(os.path.lexists(self.skill(self.claude)))
        self.assertTrue(any("미리 보기" in line for line in self.lines))

    def test_uninstall_removes_only_what_it_placed_and_keeps_the_source(self):
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.run_main("--uninstall"), 0)
        self.assertFalse(os.path.lexists(self.skill(self.claude)))
        for kept in ("SKILL.md", os.path.join("scripts", "ledger.py"), os.path.join("references", "ledger.md")):
            self.assertTrue(os.path.isfile(os.path.join(install.SOURCES["ko"], kept)), kept)  # 링크만 지우고 원본은 그대로다
        os.makedirs(self.skill(self.codex))  # 남의 것
        self.assertEqual(self.run_main("--uninstall"), 1)
        self.assertTrue(os.path.isdir(self.skill(self.codex)))

    def test_project_mode_points_at_project_folders(self):
        project = os.path.join(self.tmp.name, "proj")
        os.makedirs(project)
        self.assertEqual(self.run_main("--project", project, "--hook", "--dry-run"), 0)
        text = "\n".join(self.lines)
        self.assertIn(os.path.join(project, ".claude", "skills", "deepdive"), text)
        self.assertIn(os.path.join(project, ".agents", "skills", "deepdive"), text)
        self.assertIn(os.path.join(project, ".claude", "settings.local.json"), text)  # 프로젝트의 훅은 이 파일에
        self.assertNotIn(self.skill(self.claude), text)  # 사용자 자리는 건드리지 않는다
        self.assertFalse(os.path.lexists(os.path.join(project, ".claude")))

    def test_project_mode_places_links(self):
        project = os.path.join(self.tmp.name, "proj")
        os.makedirs(project)
        try:
            code = self.run_main("--project", project)
        except PermissionError as e:
            # 어떤 울타리(샌드박스)는 .claude 라는 이름의 폴더를 만들지 못하게 한다.
            self.skipTest("이 환경은 프로젝트의 .claude 폴더를 만들지 못하게 한다: %s" % e)
        self.assertEqual(code, 0)
        self.assert_linked(os.path.join(project, ".claude", "skills", "deepdive"))
        self.assert_linked(os.path.join(project, ".agents", "skills", "deepdive"))
        self.assertFalse(os.path.lexists(self.skill(self.claude)))

    def test_missing_project_folder_is_reported(self):
        self.assertEqual(self.run_main("--project", os.path.join(self.tmp.name, "nowhere")), 1)
        self.assertTrue(any("프로젝트 폴더가 없다" in line for line in self.lines))

    def test_missing_project_folder_fails_even_when_another_target_works(self):
        extra = os.path.join(self.tmp.name, "extra-skills")
        code = self.run_main("--project", os.path.join(self.tmp.name, "nowhere"), "--target", extra)
        self.assertEqual(code, 1)
        self.assert_linked(os.path.join(extra, "deepdive"))

    def test_extra_target(self):
        extra = os.path.join(self.tmp.name, "extra-skills")
        self.assertEqual(self.run_main("--target", extra), 0)
        self.assert_linked(os.path.join(extra, "deepdive"))


    def write_mark(self, path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("# 다른 지시\n\n" + install.ALWAYS_ON_MARK + "\n\n…\n")
        except PermissionError as e:
            # 어떤 울타리(샌드박스)는 CLAUDE.md · AGENTS.md 라는 이름의 파일을 만들지 못하게 한다.
            self.skipTest("이 환경은 지시 파일을 만들지 못하게 한다: %s" % e)

    def test_status_reads_the_text_and_the_hook(self):
        """지시 파일의 이름과 상관없이, 글이나 훅이 있으면 켜짐으로 본다(울타리 밖에서는 아래 두 시험이 실제 이름으로 본다)."""
        self.assertEqual(self.run_main(), 0)
        dst = self.skill(self.claude)
        doc = os.path.join(self.tmp.name, "instructions.md")
        settings = os.path.join(self.claude, "settings.json")
        on, line = install.status_line("Claude Code", dst, doc, settings)
        self.assertEqual((on, line), (False, "Claude Code: 스킬 있음 · 훅 없음 · 늘 켜기 글 없음 → 요청마다 안 켜짐"))
        with open(doc, "w", encoding="utf-8") as f:
            f.write(install.ALWAYS_ON_MARK + "\n")
        on, line = install.status_line("Claude Code", dst, doc, settings)
        self.assertEqual((on, line), (True, "Claude Code: 스킬 있음 · 훅 없음 · 늘 켜기 글 있음 → 요청마다 켜짐"))
        on, line = install.status_line("Codex", dst, doc, None)
        self.assertEqual((on, line), (True, "Codex: 스킬 있음 · 늘 켜기 글 있음 → 요청마다 켜짐"))
        on, _ = install.status_line("Codex", os.path.join(self.tmp.name, "nowhere"), doc, None)
        self.assertFalse(on)  # 스킬이 없으면 글이 있어도 켜지지 않는다

    def test_plain_install_says_neither_tool_is_on_yet(self):
        self.assertEqual(self.run_main(), 0)
        text = "\n".join(self.lines)
        self.assertIn("Claude Code: 스킬 있음 · 훅 없음 · 늘 켜기 글 없음 → 요청마다 안 켜짐", text)
        self.assertIn("Codex: 스킬 있음 · 늘 켜기 글 없음 → 요청마다 안 켜짐", text)
        self.assertIn("이대로는 요청마다 켜지지 않는다", text)
        self.assertIn("CLAUDE_CONFIG_DIR=<설정 폴더>", text)  # 다른 설정 폴더를 쓰는 세션은 따로 깔아야 한다고 알린다

    def test_hook_turns_claude_code_on_but_codex_still_needs_the_text(self):
        self.assertEqual(self.run_main("--hook"), 0)
        text = "\n".join(self.lines)
        self.assertIn("Claude Code: 스킬 있음 · 훅 있음 · 늘 켜기 글 없음 → 요청마다 켜짐", text)
        self.assertIn("Codex: 스킬 있음 · 늘 켜기 글 없음 → 요청마다 안 켜짐", text)
        self.assertIn("Codex: 늘 켜기 글(", text)
        self.assertNotIn("Claude Code: --hook 을 붙여", text)

    def test_text_in_claude_md_also_counts_as_on(self):
        self.write_mark(os.path.join(self.claude, "CLAUDE.md"))
        self.assertEqual(self.run_main(), 0)
        self.assertIn("Claude Code: 스킬 있음 · 훅 없음 · 늘 켜기 글 있음 → 요청마다 켜짐", "\n".join(self.lines))

    def test_check_changes_nothing(self):
        self.assertEqual(self.run_main("--check"), 1)
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "skills")))  # 아무것도 놓지 않는다
        self.assertFalse(os.path.exists(os.path.join(self.claude, "settings.json")))
        self.assertIn("Claude Code: 스킬 없음 · 훅 없음 · 늘 켜기 글 없음 → 요청마다 안 켜짐", "\n".join(self.lines))
        self.assertIn("Claude Code: 스킬부터 놓는다", "\n".join(self.lines))

    def test_check_passes_when_every_place_is_on(self):
        self.run_main("--hook")
        self.write_mark(os.path.join(self.codex, "AGENTS.md"))
        self.assertEqual(self.run_main("--check"), 0)
        self.assertIn("Codex: 스킬 있음 · 늘 켜기 글 있음 → 요청마다 켜짐", "\n".join(self.lines))

    def test_mark_is_the_first_line_of_the_always_on_text(self):
        with open(install.SNIPPETS["ko"], encoding="utf-8") as f:
            self.assertEqual(f.readline().strip(), install.ALWAYS_ON_MARK)


class HookTest(unittest.TestCase):
    """--hook 이 다른 훅을 끄지 않고, 우리 것만 넣고 빼는지 본다."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = os.path.join(self.tmp.name, "claude")
        os.makedirs(self.claude)
        self.env = {"HOME": self.tmp.name, "CLAUDE_CONFIG_DIR": self.claude, "CODEX_HOME": os.path.join(self.tmp.name, "none")}
        self.settings = os.path.join(self.claude, "settings.json")
        self.lines = []

    def run_main(self, *argv):
        self.lines = []
        return install.main(list(argv), env=self.env, out=self.lines.append)

    def write(self, data_or_text):
        with open(self.settings, "w", encoding="utf-8") as f:
            f.write(data_or_text if isinstance(data_or_text, str) else json.dumps(data_or_text, ensure_ascii=False, indent=2))

    def read(self):
        with open(self.settings, encoding="utf-8") as f:
            return f.read()

    def ours(self, data):
        return [h for g in data["hooks"]["UserPromptSubmit"] for h in g["hooks"] if install.is_our_hook(h)]

    def test_adds_to_the_existing_array_and_keeps_every_other_hook(self):
        self.write(HARNESS_LIKE)
        self.assertEqual(self.run_main("--hook"), 0)
        text = self.read()
        self.assertEqual(text.count('"UserPromptSubmit"'), 1)  # 같은 키를 새로 만들지 않는다
        data = json.loads(text)
        groups = data["hooks"]["UserPromptSubmit"]
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0], HARNESS_LIKE["hooks"]["UserPromptSubmit"][0])  # 하네스의 훅이 그대로 앞에 있다
        self.assertEqual(data["hooks"]["Stop"], HARNESS_LIKE["hooks"]["Stop"])
        self.assertIs(data["autoMemoryEnabled"], False)
        self.assertEqual(len(self.ours(data)), 1)
        self.assertIn("prompt_check.py", self.ours(data)[0]["command"])
        with open(self.settings + install.BACKUP_SUFFIX, encoding="utf-8") as f:
            self.assertEqual(json.load(f), HARNESS_LIKE)  # 바꾸기 전의 판을 떠 둔다

    def test_second_run_adds_nothing(self):
        self.write(HARNESS_LIKE)
        self.run_main("--hook")
        before = self.read()
        self.assertEqual(self.run_main("--hook"), 0)
        self.assertEqual(self.read(), before)
        self.assertTrue(any("이미 있다" in line for line in self.lines))

    def test_creates_the_settings_file_when_there_is_none(self):
        self.assertEqual(self.run_main("--hook"), 0)
        self.assertEqual(len(self.ours(json.loads(self.read()))), 1)
        self.assertFalse(os.path.exists(self.settings + install.BACKUP_SUFFIX))

    def test_dry_run_writes_nothing(self):
        self.write(HARNESS_LIKE)
        before = self.read()
        self.assertEqual(self.run_main("--hook", "--dry-run"), 0)
        self.assertEqual(self.read(), before)
        self.assertTrue(any("미리 보기" in line and "1 묶음 뒤에" in line for line in self.lines))

    def test_unreadable_settings_are_left_alone(self):
        broken = '{ // 주석이 든 설정\n  "hooks": {}\n}\n'
        self.write(broken)
        self.assertEqual(self.run_main("--hook"), 1)
        self.assertEqual(self.read(), broken)
        self.assertTrue(any("읽지 못해서" in line for line in self.lines))

    def test_uninstall_takes_out_only_our_hook(self):
        self.write(HARNESS_LIKE)
        self.run_main("--hook")
        self.assertEqual(self.run_main("--uninstall"), 0)
        self.assertEqual(json.loads(self.read()), HARNESS_LIKE)

    def test_uninstall_drops_keys_it_emptied(self):
        self.run_main("--hook")
        self.assertEqual(self.run_main("--uninstall"), 0)
        self.assertEqual(json.loads(self.read()), {})

    def test_hook_from_an_earlier_version_at_another_place_is_replaced(self):
        """앞 판은 python 과 클론의 스크립트만 적었다. 클론을 옮긴 뒤 새 자리에서 다시 깔면 그 훅이 남아 프롬프트를 막았다."""
        self.write(EARLIER)
        self.assertEqual(self.run_main("--hook"), 0)
        commands = [h["command"] for g in json.loads(self.read())["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
        self.assertEqual(len(commands), 1, commands)
        self.assertIn(install.HOOK_FILE, commands[0])
        self.assertTrue(any("바꿨다" in line for line in self.lines), self.lines)

    def test_uninstall_takes_out_a_hook_from_an_earlier_version_at_another_place(self):
        self.write(EARLIER)
        self.assertEqual(self.run_main("--uninstall"), 0)
        self.assertEqual(json.loads(self.read()), {})

    def test_someone_elses_prompt_check_hook_is_left_alone(self):
        theirs = {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "/usr/bin/python3 /home/u/.claude/hooks/prompt_check.py"}]},
                                                 {"hooks": [{"type": "command", "command": "/usr/bin/python3 /x/deepdive-tools/hooks/stop.py"}]}]}}
        self.write(theirs)
        self.run_main("--hook")
        self.assertEqual(self.run_main("--uninstall"), 0)
        self.assertEqual(json.loads(self.read()), theirs)

    def test_a_wrapper_of_ones_own_that_calls_our_script_is_left_alone(self):
        wrapper = "/usr/bin/python3 %s; ./mine.sh" % install.HOOK_FILE
        self.write({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": wrapper}]}]}})
        self.assertEqual(self.run_main("--hook"), 0)
        commands = [h["command"] for g in json.loads(self.read())["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
        self.assertIn(wrapper, commands)

    def test_no_hook_flag_means_no_settings_change(self):
        self.write(HARNESS_LIKE)
        before = self.read()
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.read(), before)


if __name__ == "__main__":
    unittest.main()
