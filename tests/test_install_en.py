# -*- coding: utf-8 -*-
"""The installer in English, and switching between the two editions. The Korean run is covered in test_install.py."""
import importlib.util
import json
import os
import shlex
import shutil
import string
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("install_en", os.path.join(ROOT, "install.py"))
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


def setUpModule():
    os.environ.pop("DEEPDIVE_LANG", None)


def run_hook(command, prompt):
    """Run a hook command as Claude Code runs a settings hook on macOS and Linux (sh -c), the message as JSON on stdin."""
    return subprocess.run(["sh", "-c", command], input=json.dumps({"prompt": prompt}), capture_output=True,
                          encoding="utf-8", timeout=60)


class Base(unittest.TestCase):
    """Scratch config folders and helpers; no tests of its own."""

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
        code = install.main(list(argv), env=self.env if env is None else env, out=self.lines.append)
        return code, "\n".join(self.lines)

    def skill(self, base):
        return os.path.join(base, "skills", "deepdive")

    def paste(self, doc, text):
        """Paste the always-on text into an instruction file. Some sandboxes forbid files with these names."""
        try:
            with open(doc, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError as e:
            self.skipTest("cannot create %s here: %s" % (os.path.basename(doc), e))

    def edition(self, base):
        with open(os.path.join(self.skill(base), "SKILL.md"), encoding="utf-8") as f:
            return "ko" if "받은 일을 겉핥기로" in f.read() else "en"


class EnglishInstallTest(Base):
    def test_default_is_the_english_edition_with_english_messages(self):
        code, text = self.run_main()
        self.assertEqual(code, 0)
        for base in (self.claude, self.codex):
            self.assertTrue(os.path.samefile(os.path.join(self.skill(base), "SKILL.md"), os.path.join(install.SOURCES["en"], "SKILL.md")))
            self.assertTrue(os.path.isfile(os.path.join(self.skill(base), "scripts", "ledger.py")))
            self.assertEqual(self.edition(base), "en")
        self.assertIn("Claude Code: linked: " + self.skill(self.claude), text)
        self.assertIn("Status:", text)
        self.assertIn("Claude Code: skill installed · hook off · always-on text not pasted → NOT on for every request", text)
        self.assertIn("Codex: skill installed · always-on text not pasted → NOT on for every request", text)
        self.assertIn("To do — as it stands, the skill is not on for every request:", text)
        self.assertIn("run again with --hook, or paste the always-on text (%s) into %s" % (install.SNIPPETS["en"], os.path.join(self.claude, "CLAUDE.md")), text)
        self.assertIn("check that a reply starts with `Depth check:`", text)
        for word in ("스킬", "훅", "깊이 점검"):
            self.assertNotIn(word, text)
        self.assertFalse(os.path.exists(os.path.join(self.claude, "settings.json")))

    def test_hook_turns_claude_code_on_and_check_agrees(self):
        code, text = self.run_main("--hook")
        self.assertEqual(code, 0)
        self.assertIn("Claude Code: added the hook: " + os.path.join(self.claude, "settings.json"), text)
        self.assertIn("Claude Code: skill installed · hook on · always-on text not pasted → ON for every request", text)
        self.assertIn("No hook is added for Codex", text)
        with open(os.path.join(self.claude, "settings.json"), encoding="utf-8") as f:
            command = json.load(f)["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
        # the English install lets the hook follow the language of each message
        self.assertTrue(run_hook(command, "Compare these two libraries.").stdout.startswith("[deepdive] Before the first tool call"))
        self.assertTrue(run_hook(command, "두 라이브러리를 비교해 줘.").stdout.startswith("[deepdive] 첫 도구를 부르기 전에"))
        code, text = self.run_main("--check")
        self.assertEqual(code, 1)  # Codex is not on yet
        with open(install.SNIPPETS["en"], encoding="utf-8") as src:
            self.paste(os.path.join(self.codex, "AGENTS.md"), src.read())
        code, text = self.run_main("--check")
        self.assertEqual(code, 0, text)
        self.assertIn("Codex: skill installed · always-on text pasted → ON for every request", text)

    def test_korean_text_pasted_also_counts_as_on(self):
        self.run_main()
        with open(install.SNIPPETS["ko"], encoding="utf-8") as src:
            self.paste(os.path.join(self.codex, "AGENTS.md"), "# 내 규칙\n\n" + src.read())
        code, text = self.run_main("--check")
        self.assertIn("Codex: skill installed · always-on text pasted → ON for every request", text)

    def test_switching_the_edition_replaces_the_installed_skill(self):
        self.run_main("--hook")
        self.assertEqual(self.edition(self.claude), "en")
        code, text = self.run_main("--lang", "ko", "--hook")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.edition(self.claude), "ko")
        self.assertIn("Claude Code: 링크했다: " + self.skill(self.claude), text)
        self.assertIn("훅을 바꿨다", text)  # still one hook, now pinned to Korean like a fresh Korean install
        with open(os.path.join(self.claude, "settings.json"), encoding="utf-8") as f:
            groups = json.load(f)["hooks"]["UserPromptSubmit"]
        self.assertEqual(len(groups), 1, groups)
        self.assertTrue(run_hook(groups[0]["hooks"][0]["command"], "Compare these two libraries.").stdout.startswith("[deepdive] 첫 도구를 부르기 전에"))
        code, text = self.run_main()  # back to English
        self.assertEqual(self.edition(self.claude), "en")
        code, text = self.run_main("--uninstall")
        self.assertEqual(code, 0, text)
        self.assertFalse(os.path.lexists(self.skill(self.claude)))
        self.assertIn("Claude Code: removed the hook", text)
        self.assertIn("remove it yourself", text)

    def test_korean_install_pins_the_hook_to_korean(self):
        code, text = self.run_main("--lang", "ko", "--hook")
        with open(os.path.join(self.claude, "settings.json"), encoding="utf-8") as f:
            command = json.load(f)["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
        self.assertTrue(run_hook(command, "Compare these two libraries.").stdout.startswith("[deepdive] 첫 도구를 부르기 전에"))
        self.assertIn("Claude Code: 스킬 있음 · 훅 있음 · 늘 켜기 글 없음 → 요청마다 켜짐", text)

    def test_language_can_come_from_the_environment(self):
        code, text = self.run_main(env=dict(self.env, DEEPDIVE_LANG="ko"))
        self.assertEqual(self.edition(self.claude), "ko")
        self.assertIn("지금 상태:", text)

    def test_foreign_folder_is_left_alone_and_dry_run_changes_nothing(self):
        os.makedirs(self.skill(self.claude))
        with open(os.path.join(self.skill(self.claude), "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("someone else's skill\n")
        code, text = self.run_main("--dry-run")
        self.assertEqual(code, 1)
        self.assertIn("Claude Code: something else is already there; left untouched", text)
        self.assertIn("Codex: (dry run) would link: " + self.skill(self.codex), text)
        self.assertFalse(os.path.lexists(self.skill(self.codex)))


class PluginCheckTest(Base):
    """`--check` must see a plugin install. The files below copy what Claude Code 2.1.325 and Codex CLI 0.153.4
    wrote when the plugin was installed from a local copy of this repository into scratch config folders."""

    def claude_plugin(self, name="deepdive", enabled=True, installed=True):
        key = name + "@deepdive-skill"
        path = os.path.join(self.claude, "settings.json")
        data = {}
        if os.path.exists(path):  # keep what is already there (a hook added by install.py, for one)
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        data["extraKnownMarketplaces"] = {"deepdive-skill": {"source": {"source": "directory", "path": "/x/repo"}}}
        data["enabledPlugins"] = {key: enabled}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.makedirs(os.path.join(self.claude, "plugins"), exist_ok=True)
        entry = [{"scope": "user", "installPath": "/x/cache/deepdive-skill/%s/0.1.0" % name, "version": "0.1.0"}]
        with open(os.path.join(self.claude, "plugins", "installed_plugins.json"), "w", encoding="utf-8") as f:
            json.dump({"version": 2, "plugins": {key: entry} if installed else {}}, f)

    def codex_plugin(self, name="deepdive-ko", enabled="true", cache=True):
        with open(os.path.join(self.codex, "config.toml"), "w", encoding="utf-8") as f:
            f.write('[marketplaces.deepdive-skill]\nsource_type = "local"\nsource = "/x/repo"\n\n'
                    '[plugins."%s@deepdive-skill"]\nenabled = %s\n' % (name, enabled))
        if cache:
            os.makedirs(os.path.join(self.codex, "plugins", "cache", "deepdive-skill", name, "0.1.0"), exist_ok=True)

    def test_claude_code_plugin_counts_as_on(self):
        self.claude_plugin()
        code, text = self.run_main("--check")
        self.assertIn("Claude Code: plugin installed (deepdive@deepdive-skill) · hook on (plugin) · always-on text not pasted → ON for every request", text)
        self.assertIn("Codex: skill missing · always-on text not pasted → NOT on for every request", text)
        self.assertIn("Codex: install the skill first (python3 install.py, or the plugin).", text)
        self.assertNotIn("Claude Code: install the skill first", text)
        self.assertEqual(code, 1)  # Codex is still off

    def test_claude_code_plugin_must_be_both_enabled_and_installed(self):
        self.claude_plugin(enabled=False)
        code, text = self.run_main("--check")
        self.assertIn("Claude Code: skill missing · hook off", text)
        self.claude_plugin(installed=False)
        code, text = self.run_main("--check")
        self.assertIn("Claude Code: skill missing · hook off", text)
        self.claude_plugin(name="someone-else")
        code, text = self.run_main("--check")
        self.assertIn("Claude Code: skill missing · hook off", text)

    def test_codex_plugin_still_needs_the_text(self):
        self.codex_plugin()
        code, text = self.run_main("--check")
        self.assertIn("Codex: plugin installed (deepdive-ko@deepdive-skill) · always-on text not pasted → NOT on for every request", text)
        self.assertIn("Codex: paste the always-on text", text)
        with open(install.SNIPPETS["en"], encoding="utf-8") as src:
            self.paste(os.path.join(self.codex, "AGENTS.md"), src.read())
        code, text = self.run_main("--check")
        self.assertIn("Codex: plugin installed (deepdive-ko@deepdive-skill) · always-on text pasted → ON for every request", text)

    def test_codex_plugin_must_be_enabled_and_in_the_cache(self):
        for kwargs in ({"enabled": "false"}, {"cache": False}, {"name": "other"}):
            shutil.rmtree(os.path.join(self.codex, "plugins"), ignore_errors=True)
            self.codex_plugin(**kwargs)
            code, text = self.run_main("--check")
            self.assertIn("Codex: skill missing", text, kwargs)

    def test_installed_twice_is_reported(self):
        self.run_main("--hook")
        self.claude_plugin()
        code, text = self.run_main("--check")
        self.assertIn("Claude Code: skill installed · plugin installed (deepdive@deepdive-skill) · hook on · always-on text not pasted → ON for every request", text)
        self.assertIn("Claude Code: installed twice, in the skills folder and as a plugin", text)

    def test_the_installed_edition_is_named_when_it_differs(self):
        """An old install linked the files of skills/deepdive one by one. That folder now holds the English edition."""
        self.run_main()
        code, text = self.run_main("--lang", "ko", "--check")
        self.assertIn("Claude Code: 깔린 스킬은 영어판이다(이번 실행은 한국어판). 바꾸려면 python3 install.py --lang ko 를 돌린다.", text)
        self.assertIn("Codex: 깔린 스킬은 영어판이다(이번 실행은 한국어판).", text)
        code, text = self.run_main("--lang", "ko")
        code, text = self.run_main("--lang", "ko", "--check")
        self.assertNotIn("깔린 스킬은", text)
        code, text = self.run_main("--check")
        self.assertIn("Claude Code: the installed skill is the Korean edition (this run is set to the English edition). To switch, run python3 install.py --lang en.", text)

    def test_edition_detection(self):
        self.assertEqual(install.installed_edition(install.SOURCES["en"]), "en")
        self.assertEqual(install.installed_edition(install.SOURCES["ko"]), "ko")
        self.assertIsNone(install.installed_edition(os.path.join(self.tmp.name, "nowhere")))


# Hooks of other tools, one of them a prompt_check.py of someone else's
OTHERS = {
    "hooks": {
        "UserPromptSubmit": [
            {"hooks": [{"type": "command", "timeout": 10, "command": "/opt/homebrew/bin/python3 /x/other-harness/hooks/user_prompt.py"}]},
            {"hooks": [{"type": "command", "command": "/usr/bin/python3 /home/u/.claude/hooks/prompt_check.py"}]},
        ],
        "Stop": [{"hooks": [{"type": "command", "timeout": 10, "command": "/opt/homebrew/bin/python3 /x/other-harness/hooks/stop.py"}]}],
    },
}


class MovedCloneTest(unittest.TestCase):
    """The clone the installer ran from is moved or deleted afterwards.

    Python exits 2 when it cannot open a script, and exit 2 from a UserPromptSubmit hook in the settings blocks the
    prompt. The prompt must still go through, and running the installer from the new place must leave one hook that
    works and a skill that loads.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = os.path.join(self.tmp.name, "claude")
        os.makedirs(self.claude)
        self.settings = os.path.join(self.claude, "settings.json")
        self.env = {"HOME": self.tmp.name, "CLAUDE_CONFIG_DIR": self.claude, "CODEX_HOME": os.path.join(self.tmp.name, "no-codex")}
        self.old = os.path.join(self.tmp.name, "old clone")  # a space in the name, so the quoting is tried too
        self.new = os.path.join(self.tmp.name, "new place")
        for part in ("install.py", "always-on.md", "always-on.ko.md", os.path.join("hooks", "prompt_check.py")):
            os.makedirs(os.path.dirname(os.path.join(self.old, part)), exist_ok=True)
            shutil.copy2(os.path.join(ROOT, part), os.path.join(self.old, part))
        for part in (os.path.join("skills", "deepdive"), os.path.join("ko", "skills", "deepdive")):
            shutil.copytree(os.path.join(ROOT, part), os.path.join(self.old, part), ignore=shutil.ignore_patterns("__pycache__"))
        self.loaded = 0

    def installer(self, where, *argv):
        """Run the install.py of a clone, as that clone (its own folder is where it installs from)."""
        self.loaded += 1
        spec = importlib.util.spec_from_file_location("install_clone_%d" % self.loaded, os.path.join(where, "install.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        lines = []
        code = module.main(list(argv), env=self.env, out=lines.append)
        return code, "\n".join(lines)

    def commands(self):
        with open(self.settings, encoding="utf-8") as f:
            groups = json.load(f).get("hooks", {}).get("UserPromptSubmit", [])
        return [h["command"] for g in groups for h in g["hooks"]]

    def test_the_hook_lets_the_prompt_through_once_its_clone_is_gone(self):
        code, text = self.installer(self.old, "--hook")
        self.assertEqual(code, 0, text)
        [command] = self.commands()
        ran = run_hook(command, "Compare these two libraries.")
        self.assertEqual((ran.returncode, ran.stdout[:10]), (0, "[deepdive]"), ran.stderr)
        shutil.move(self.old, self.new)
        ran = run_hook(command, "Compare these two libraries.")
        self.assertEqual((ran.returncode, ran.stdout), (0, ""), ran.stderr)  # exit 2 here would block every prompt

    def test_installing_again_from_the_new_place_leaves_one_hook_that_runs(self):
        self.installer(self.old, "--hook")
        shutil.move(self.old, self.new)
        self.installer(self.new, "--hook")
        commands = self.commands()
        self.assertEqual(len(commands), 1, commands)
        self.assertIn(os.path.join(self.new, "hooks", "prompt_check.py"), commands[0])
        ran = run_hook(commands[0], "Compare these two libraries.")
        self.assertEqual((ran.returncode, ran.stdout[:10]), (0, "[deepdive]"), ran.stderr)

    def test_installing_again_from_the_new_place_relinks_the_skill(self):
        self.installer(self.old)
        shutil.move(self.old, self.new)
        code, text = self.installer(self.new)
        self.assertEqual(code, 0, text)
        placed = os.path.join(self.claude, "skills", "deepdive", "SKILL.md")
        self.assertTrue(os.path.isfile(placed), text)
        self.assertTrue(os.path.samefile(placed, os.path.join(self.new, "skills", "deepdive", "SKILL.md")))

    def test_uninstall_from_the_new_place_takes_out_the_old_hook_and_keeps_the_others(self):
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump(OTHERS, f)
        self.installer(self.old, "--hook")
        shutil.move(self.old, self.new)
        code, text = self.installer(self.new, "--uninstall")
        with open(self.settings, encoding="utf-8") as f:
            self.assertEqual(json.load(f), OTHERS, text)

    def test_a_hook_of_version_0_1_0_from_a_clone_without_deepdive_in_its_path_is_replaced(self):
        python = shutil.which("python3") or sys.executable
        script = os.path.join(self.old, "hooks", "prompt_check.py")
        self.assertNotIn("deepdive", script.lower())
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "%s %s" % (shlex.quote(python), shlex.quote(script)), "timeout": 5}]}]}}, f)
        self.installer(self.old, "--hook")
        commands = self.commands()
        self.assertEqual(len(commands), 1, commands)
        self.assertTrue(commands[0].startswith("DEEPDIVE_HOOK="), commands)

    def test_check_names_the_script_a_hook_has_lost(self):
        self.installer(self.old, "--hook")
        shutil.move(self.old, self.new)
        code, text = self.installer(self.new, "--check")
        self.assertEqual(code, 1, text)
        self.assertIn("hook runs a file that is gone (%s)" % os.path.join(self.old, "hooks", "prompt_check.py"), text)
        self.assertIn("Run python3 install.py --hook again from where deepdive is now", text)


class CheckHookTest(Base):
    """`--check` must name a hook of ours that cannot run, whatever else turns the skill on."""

    def settings_with(self, command):
        with open(os.path.join(self.claude, "settings.json"), "w", encoding="utf-8") as f:
            json.dump({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": command, "timeout": 5}]}]}}, f)

    def check(self):
        return self.run_main("--check", env=dict(self.env, CODEX_HOME=os.path.join(self.tmp.name, "no-codex")))

    def test_a_dead_hook_of_version_0_1_0_is_named_even_with_the_plugin(self):
        self.settings_with("/usr/bin/python3 /gone/deepdive-skill/hooks/prompt_check.py")
        PluginCheckTest.claude_plugin(self)
        code, text = self.check()
        self.assertEqual(code, 1, text)
        self.assertIn("/gone/deepdive-skill/hooks/prompt_check.py", text)
        self.assertIn("blocks every prompt", text)
        self.assertIn("→ NOT on for every request", text)

    def test_a_dead_hook_is_a_to_do_even_when_the_text_is_pasted(self):
        self.run_main()
        with open(install.SNIPPETS["en"], encoding="utf-8") as src:
            self.paste(os.path.join(self.claude, "CLAUDE.md"), src.read())
        self.settings_with('DEEPDIVE_HOOK=/gone/deepdive-skill/hooks/prompt_check.py; [ -f "$DEEPDIVE_HOOK" ] && /usr/bin/python3 "$DEEPDIVE_HOOK" || true')
        code, text = self.check()
        self.assertEqual(code, 1, text)
        self.assertIn("Run python3 install.py --hook again from where deepdive is now", text)
        self.assertIn("→ ON for every request", text)  # the pasted text turns it on; the dead hook is a leftover
        self.assertNotIn("as it stands, the skill is not on", text)

    def test_a_hook_whose_python_is_gone_is_named(self):
        self.run_main()
        self.settings_with('DEEPDIVE_HOOK=%s; [ -f "$DEEPDIVE_HOOK" ] && /gone/bin/python3 "$DEEPDIVE_HOOK" || true' % install.HOOK_FILE)
        code, text = self.check()
        self.assertEqual(code, 1, text)
        self.assertIn("hook runs a file that is gone (/gone/bin/python3)", text)

    def test_a_working_hook_of_version_0_1_0_gets_a_note_to_update_it(self):
        self.run_main()
        self.settings_with("%s %s" % (shlex.quote(sys.executable), shlex.quote(install.HOOK_FILE)))
        code, text = self.check()
        self.assertIn("Claude Code: skill installed · hook on", text)
        self.assertIn("the form version 0.1.0 wrote", text)

    def test_a_copy_placed_from_another_clone_is_left_alone(self):
        """A copy carries our marker too, but it may be someone else's, committed to a project. Only links into a
        place that has moved are taken as ours."""
        dst = self.skill(self.claude)
        os.makedirs(dst)
        with open(os.path.join(dst, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("a teammate's copy\n")
        with open(os.path.join(dst, install.MARKER), "w", encoding="utf-8") as f:
            f.write("/home/teammate/deepdive-skill/skills/deepdive\n")
        code, text = self.run_main()
        self.assertEqual(code, 1, text)
        code, text = self.run_main("--uninstall")
        with open(os.path.join(dst, "SKILL.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "a teammate's copy\n")


class TableTest(unittest.TestCase):
    def test_messages_have_the_same_keys_and_the_same_fields(self):
        self.assertEqual(sorted(install.MSG["en"]), sorted(install.MSG["ko"]))
        for key in install.MSG["en"]:
            fields = [sorted(n for _, n, _, _ in string.Formatter().parse(install.MSG[lang][key]) if n) for lang in install.LANGS]
            self.assertEqual(fields[0], fields[1], key)

    def test_always_on_marks_are_the_first_lines_of_the_two_texts(self):
        firsts = []
        for lang in install.LANGS:
            with open(install.SNIPPETS[lang], encoding="utf-8") as f:
                firsts.append(f.readline().strip())
        self.assertEqual(sorted(firsts), sorted(install.ALWAYS_ON_MARKS))

    def test_both_editions_have_the_same_files(self):
        def tree(root):
            return sorted(os.path.relpath(os.path.join(top, n), root) for top, _, names in os.walk(root) for n in names if not n.endswith(".pyc") and n != ".DS_Store")
        self.assertEqual(tree(install.SOURCES["en"]), tree(install.SOURCES["ko"]))
        self.assertEqual(tree(install.SOURCES["en"]), ["SKILL.md", "agents/openai.yaml", "references/ledger.md", "references/verify.md", "scripts/ledger.py"])

    def test_both_skill_texts_have_the_same_sections(self):
        counts = []
        for lang in install.LANGS:
            with open(os.path.join(install.SOURCES[lang], "SKILL.md"), encoding="utf-8") as f:
                text = f.read()
            counts.append((text.count("\n## "), text.count("ledger.py fetch"), text.count("ledger.py fill"), text.count("ledger.py count")))
            self.assertTrue(text.startswith("---\nname: deepdive\n"), lang)
        self.assertEqual(counts[0], counts[1])


if __name__ == "__main__":
    unittest.main()
