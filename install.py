#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install the deepdive skill for Claude Code and Codex.

    python3 install.py                   install into both tools' user folders (as links)
    python3 install.py --lang ko         install the Korean edition, and talk in Korean (한국어판)
    python3 install.py --hook            also add the per-request hook to Claude Code's settings
    python3 install.py --dry-run         only show what would be done; change nothing
    python3 install.py --copy            copy instead of linking
    python3 install.py --project DIR     install into that project's .claude/skills and .agents/skills
    python3 install.py --target DIR      also install into that skills folder (repeatable)
    python3 install.py --uninstall       remove what this script installed (skill and hook)
    python3 install.py --check           change nothing; show per place whether the skill is on for every request
                                         (it also recognises a plugin install, and says which edition is installed)

The user folders are CLAUDE_CONFIG_DIR (else ~/.claude) and CODEX_HOME (else ~/.codex), under `skills`.
The files and folders inside the skill folder are linked one by one.
The hook is added as one entry to the UserPromptSubmit array in Claude Code's settings
(settings.json; for a project, .claude/settings.local.json). It never creates the key anew next to an
existing one: with two equal keys in JSON only the last survives, which would switch other hooks off.
The hook command runs the script only while it is there, so moving or deleting this folder turns the hook
off instead of blocking every prompt. Run it with --hook again from the new place to put it back.
CLAUDE.md and AGENTS.md are never edited. The text to paste there is in always-on.md (Korean: always-on.ko.md).
Standard library only. Python 3.9+.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import sys

NAME = "deepdive"
MARKER = ".installed-by-deepdive"
LANGS = ("en", "ko")
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = {"en": os.path.join(HERE, "skills", NAME), "ko": os.path.join(HERE, "ko", "skills", NAME)}
SNIPPETS = {"en": os.path.join(HERE, "always-on.md"), "ko": os.path.join(HERE, "always-on.ko.md")}
SOURCE, SNIPPET = SOURCES["en"], SNIPPETS["en"]
HOOK_FILE = os.path.join(HERE, "hooks", "prompt_check.py")
HOOK_VAR = "DEEPDIVE_HOOK"  # the shell variable that holds the script in the hook command; it also marks the command as ours
HOOK_EVENT = "UserPromptSubmit"
BACKUP_SUFFIX = ".before-deepdive"
# The first line of always-on.md / always-on.ko.md. Whether the text was pasted is decided by these lines.
ALWAYS_ON_MARKS = ("## Depth check (deepdive)", "## 깊이 점검 (deepdive)")
ALWAYS_ON_MARK = ALWAYS_ON_MARKS[1]
LEAVE_OUT = ("evals", "__pycache__", ".DS_Store", MARKER)
# Plugin names in .claude-plugin/marketplace.json, and the edition each one carries.
PLUGIN_NAMES = {"deepdive": "en", "deepdive-ko": "ko"}
HANGUL = re.compile(r"[가-힣]")
CODEX_PLUGIN_TABLE = re.compile(r'^\[plugins\."(([\w.-]+)@([\w.-]+))"\]\s*(?:#.*)?$')

MSG = {
    "ko": {
        "other_exists": "이미 다른 것이 있어서 손대지 않았다: {dst}",
        "already_placed": "이미 놓여 있다: {dst}",
        "dry_link": "(미리 보기) 링크한다: {dst}",
        "dry_copy": "(미리 보기) 복사한다: {dst}",
        "done_link": "링크했다: {dst}",
        "done_copy": "복사했다: {dst}",
        "done_fallback": "(링크를 만들 수 없어서: {e}) 복사했다: {dst}",
        "nothing_placed": "놓인 것이 없다: {dst}",
        "not_ours": "이 스크립트가 놓은 것이 아니어서 손대지 않았다: {dst}",
        "dry_remove": "(미리 보기) 걷는다: {dst}",
        "removed": "걷었다: {dst}",
        "settings_unreadable": "설정 파일을 읽지 못해서 손대지 않았다: {path} ({e})",
        "settings_not_object": "설정 파일의 맨 위가 객체가 아니어서 손대지 않았다: {path}",
        "hooks_shape": "설정의 hooks 꼴이 예상과 달라서 손대지 않았다: {path}",
        "hook_exists": "훅이 이미 있다: {path}",
        "hook_note": " ({event} 배열에 이미 있던 {n} 묶음 뒤에 더한다)",
        "dry_hook": "(미리 보기) 훅을 넣는다: {path}{note}",
        "hook_added": "훅을 넣었다: {path}{note}",
        "dry_rehook": "(미리 보기) 훅을 바꾼다: {path} (전의 훅은 {old} 를 돌렸다)",
        "hook_replaced": "훅을 바꿨다: {path} (전의 훅은 {old} 를 돌렸다)",
        "dry_unhook": "(미리 보기) 훅을 뺀다: {path}",
        "hook_removed": "훅을 뺐다: {path}",
        "skill_yes": "스킬 있음", "skill_no": "스킬 없음",
        "plugin_yes": "플러그인 있음({names})",
        "hook_yes": "훅 있음", "hook_no": "훅 없음", "hook_plugin": "훅 있음(플러그인)",
        "hook_gone": "훅이 돌릴 파일 없음({path})",
        "old_hook": "{label}: {settings} 의 훅은 0.1.0 판의 꼴이라, 이 폴더를 옮기거나 지우면 모든 프롬프트를 막는다. python3 install.py --hook 을 다시 돌려 바꾼다.",
        "text_yes": "늘 켜기 글 있음", "text_no": "늘 켜기 글 없음",
        "on": "요청마다 켜짐", "off": "요청마다 안 켜짐",
        "status_head": "지금 상태:",
        "todo_head": "다음에 하실 일 — 이대로는 요청마다 켜지지 않는다:",
        "todo_head_plain": "다음에 하실 일:",
        "todo_skill": "{label}: 스킬부터 놓는다(python3 install.py, 또는 플러그인으로 깐다).",
        "twice": "{label}: 스킬 폴더와 플러그인, 두 길로 깔려 있다. 같은 스킬과 훅이 두 번 든다. 하나만 남긴다: python3 install.py --uninstall, 또는 플러그인을 지운다.",
        "edition_note": "{label}: 깔린 스킬은 {installed}이다(이번 실행은 {wanted}). 바꾸려면 python3 install.py --lang {code} 를 돌린다.",
        "ed_en": "영어판", "ed_ko": "한국어판",
        "todo_hook_or_text": "{label}: --hook 을 붙여 다시 돌리거나, 늘 켜기 글({snippet})을 {doc} 에 붙인다.",
        "todo_text": "{label}: 늘 켜기 글({snippet})을 {doc} 에 붙인다.",
        "todo_rehook": "{label}: 훅이 돌릴 파일이 없다({path}). deepdive 가 지금 있는 자리에서 python3 install.py --hook 을 다시 돌리거나, --uninstall 로 걷거나, {settings} 에서 그 훅을 지운다.",
        "todo_rehook_blocking": "{label}: 훅이 돌릴 파일이 없다({path}). 0.1.0 판의 꼴이라 이대로는 모든 프롬프트가 막힌다. deepdive 가 지금 있는 자리에서 python3 install.py --hook 을 다시 돌리거나, --uninstall 로 걷거나, {settings} 에서 그 훅을 지운다.",
        "other_config": "다른 설정 폴더를 쓰는 세션은 CLAUDE_CONFIG_DIR=<설정 폴더> 를 붙여 따로 깔고 따로 확인한다.",
        "cannot_know": "자리가 맞아도 세션이 스킬을 읽어 들이는지는 여기서 알 수 없다. 그곳의 새 세션에서 첫 줄이 「깊이 점검:」인지 본다.",
        "no_project": "프로젝트 폴더가 없다: {root}",
        "no_config": "{label}: 설정 폴더가 없어서 건너뛴다({base})",
        "label_cc_project": "Claude Code(프로젝트)", "label_codex_project": "Codex(프로젝트)", "label_extra": "더한 자리",
        "no_skill_source": "스킬 폴더를 찾지 못했다: {src}",
        "no_target": "놓을 자리가 없다.",
        "codex_no_hook": "Codex 에는 훅을 넣지 않는다. 훅의 꼴을 확인하지 못했다. Codex 는 붙인 글로 켠다.",
        "uninstall_note": "CLAUDE.md · AGENTS.md 에 붙인 「깊이 점검」 글은 직접 지운다.",
        "dry_after": "(미리 보기) 깐 뒤에는 자리마다 요청마다 켜지는지를 보인다. 이 스크립트는 CLAUDE.md · AGENTS.md 를 고치지 않는다.",
    },
    "en": {
        "other_exists": "something else is already there; left untouched: {dst}",
        "already_placed": "already in place: {dst}",
        "dry_link": "(dry run) would link: {dst}",
        "dry_copy": "(dry run) would copy: {dst}",
        "done_link": "linked: {dst}",
        "done_copy": "copied: {dst}",
        "done_fallback": "(could not link: {e}) copied: {dst}",
        "nothing_placed": "nothing installed at: {dst}",
        "not_ours": "not installed by this script; left untouched: {dst}",
        "dry_remove": "(dry run) would remove: {dst}",
        "removed": "removed: {dst}",
        "settings_unreadable": "could not read the settings file; left untouched: {path} ({e})",
        "settings_not_object": "the settings file is not a JSON object at the top; left untouched: {path}",
        "hooks_shape": "unexpected shape of `hooks` in the settings; left untouched: {path}",
        "hook_exists": "the hook is already there: {path}",
        "hook_note": " (appended after the {n} group(s) already in {event})",
        "dry_hook": "(dry run) would add the hook: {path}{note}",
        "hook_added": "added the hook: {path}{note}",
        "dry_rehook": "(dry run) would replace the hook: {path} (the old one ran {old})",
        "hook_replaced": "replaced the hook: {path} (the old one ran {old})",
        "dry_unhook": "(dry run) would remove the hook: {path}",
        "hook_removed": "removed the hook: {path}",
        "skill_yes": "skill installed", "skill_no": "skill missing",
        "plugin_yes": "plugin installed ({names})",
        "hook_yes": "hook on", "hook_no": "hook off", "hook_plugin": "hook on (plugin)",
        "hook_gone": "hook runs a file that is gone ({path})",
        "old_hook": "{label}: the hook in {settings} is in the form version 0.1.0 wrote, which blocks every prompt once this folder is moved or deleted. Run python3 install.py --hook again to update it.",
        "text_yes": "always-on text pasted", "text_no": "always-on text not pasted",
        "on": "ON for every request", "off": "NOT on for every request",
        "status_head": "Status:",
        "todo_head": "To do — as it stands, the skill is not on for every request:",
        "todo_head_plain": "To do:",
        "todo_skill": "{label}: install the skill first (python3 install.py, or the plugin).",
        "twice": "{label}: installed twice, in the skills folder and as a plugin, so the skill and the hook load twice. Keep one: python3 install.py --uninstall, or uninstall the plugin.",
        "edition_note": "{label}: the installed skill is {installed} (this run is set to {wanted}). To switch, run python3 install.py --lang {code}.",
        "ed_en": "the English edition", "ed_ko": "the Korean edition",
        "todo_hook_or_text": "{label}: run again with --hook, or paste the always-on text ({snippet}) into {doc}.",
        "todo_text": "{label}: paste the always-on text ({snippet}) into {doc}.",
        "todo_rehook": "{label}: the hook runs a file that is gone ({path}). Run python3 install.py --hook again from where deepdive is now, or --uninstall, or remove that hook from {settings}.",
        "todo_rehook_blocking": "{label}: the hook runs a file that is gone ({path}), and in the form version 0.1.0 wrote that blocks every prompt. Run python3 install.py --hook again from where deepdive is now, or --uninstall, or remove that hook from {settings}.",
        "other_config": "Sessions that use another config folder need their own install: run again with CLAUDE_CONFIG_DIR=<that folder>.",
        "cannot_know": "This script cannot tell whether a session really loads the skill. Open a new session there and check that a reply starts with `Depth check:`.",
        "no_project": "no such project folder: {root}",
        "no_config": "{label}: no config folder, skipped ({base})",
        "label_cc_project": "Claude Code (project)", "label_codex_project": "Codex (project)", "label_extra": "extra target",
        "no_skill_source": "skill folder not found: {src}",
        "no_target": "Nowhere to install.",
        "codex_no_hook": "No hook is added for Codex: its hook format has not been verified here. For Codex, paste the always-on text.",
        "uninstall_note": "If you pasted the always-on text into CLAUDE.md or AGENTS.md, remove it yourself.",
        "dry_after": "(dry run) After installing, this shows per place whether the skill is on for every request. This script never edits CLAUDE.md or AGENTS.md.",
    },
}


def pick_lang(lang=None, env=None):
    for value in (lang, (env or {}).get("DEEPDIVE_LANG"), os.environ.get("DEEPDIVE_LANG")):
        if value and value.strip().lower() in LANGS:
            return value.strip().lower()
    return "en"


def say(lang, key, **kw):
    return MSG[lang][key].format(**kw)


def same(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def entries(src):
    return sorted(e for e in os.listdir(src) if e not in LEAVE_OUT)


def is_ours(dst, src=None):
    """Was dst put there by this script: an old whole-folder link, or a folder with our marker that was placed from this
    clone (either edition) or that holds links into the place its marker names (a clone that has moved since).
    Copies placed from elsewhere are left alone: they may be someone else's, committed to a project."""
    ours = list(SOURCES.values()) + ([src] if src else [])
    if os.path.islink(dst):
        return any(same(dst, s) for s in ours)
    marker = os.path.join(dst, MARKER)
    if not os.path.isfile(marker):
        return False
    with open(marker, encoding="utf-8") as f:
        placed = f.read().strip()
    if any(same(placed, s) for s in ours):
        return True
    links = [os.path.join(dst, e) for e in os.listdir(dst) if os.path.islink(os.path.join(dst, e))]
    return bool(placed) and any(os.readlink(link).startswith(placed + os.sep) for link in links)


def up_to_date(src, dst):
    """Is the linked dst the same shape as the skill folder is now?"""
    if os.path.islink(dst) or not os.path.isdir(dst):
        return False
    want = entries(src)
    if sorted(e for e in os.listdir(dst) if e != MARKER) != want:
        return False
    return all(os.path.islink(os.path.join(dst, e)) and same(os.path.join(dst, e), os.path.join(src, e)) for e in want)


def remove_path(path):
    if os.path.islink(path):
        os.unlink(path)
    else:
        shutil.rmtree(path)  # links inside are removed as links; what they point at stays


def fill(src, dst, copy):
    for e in entries(src):
        s, d = os.path.join(src, e), os.path.join(dst, e)
        if not copy:
            os.symlink(s, d)
        elif os.path.isdir(s):
            shutil.copytree(s, d, ignore=shutil.ignore_patterns(*LEAVE_OUT))
        else:
            shutil.copy2(s, d)


def place(src, dst, copy=False, dry=False, lang="en"):
    exists = os.path.lexists(dst)
    if exists and not is_ours(dst, src):
        return False, say(lang, "other_exists", dst=dst)
    if exists and not copy and up_to_date(src, dst):
        return True, say(lang, "already_placed", dst=dst)
    if dry:
        return True, say(lang, "dry_copy" if copy else "dry_link", dst=dst)
    if exists:
        remove_path(dst)
    os.makedirs(dst)
    message = say(lang, "done_copy" if copy else "done_link", dst=dst)
    try:
        fill(src, dst, copy)
    except OSError as e:
        if copy:
            raise
        shutil.rmtree(dst)
        os.makedirs(dst)
        fill(src, dst, True)
        message = say(lang, "done_fallback", e=e, dst=dst)
    with open(os.path.join(dst, MARKER), "w", encoding="utf-8") as f:
        f.write(src + "\n")
    return True, message


def remove(src, dst, dry=False, lang="en"):
    if not os.path.lexists(dst):
        return True, say(lang, "nothing_placed", dst=dst)
    if not is_ours(dst, src):
        return False, say(lang, "not_ours", dst=dst)
    if dry:
        return True, say(lang, "dry_remove", dst=dst)
    remove_path(dst)
    return True, say(lang, "removed", dst=dst)


# ---- the hook: one entry added to / removed from the UserPromptSubmit array in Claude Code's settings ----


def hook_command(env, lang="en"):
    """The shell command for the settings. It runs the script only while the script is there.

    Python exits 2 when it cannot open a script, and on UserPromptSubmit a settings hook that exits 2 blocks the
    prompt. So if this folder is moved or deleted, the command does nothing and exits 0 instead.
    """
    python = shutil.which("python3", path=env.get("PATH")) or sys.executable
    run = '%s "$%s"' % (shlex.quote(python), HOOK_VAR) + (" --lang ko" if lang == "ko" else "")
    return '%s=%s; [ -f "$%s" ] && %s || true' % (HOOK_VAR, shlex.quote(HOOK_FILE), HOOK_VAR, run)


def hook_parts(entry):
    """(python, script, guarded) for a deepdive hook entry, or None if the entry is not ours.

    Ours are the two forms this script has written: the guarded command of hook_command() (guarded is True), and the
    bare `<python> <script> [--lang xx]` of version 0.1.0, when the script is this clone's or its path names deepdive.
    That one may point at a clone that has moved since, and then it blocks every prompt. Any other command is left
    alone, even one that runs our script among other things: it is someone's own.
    """
    command = entry.get("command") if isinstance(entry, dict) else None
    if not isinstance(command, str):
        return None
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        words = list(lex)
    except ValueError:
        return None
    if words and words[0].startswith(HOOK_VAR + "="):
        python = words[words.index("&&") + 1] if "&&" in words[:-1] else None
        return python, words[0][len(HOOK_VAR) + 1:], True
    if len(words) in (2, 4) and os.path.basename(words[0]).startswith("python") and (len(words) == 2 or words[2] == "--lang"):
        script = words[1]
        if script.replace("\\", "/").endswith("/hooks/prompt_check.py") and (same(script, HOOK_FILE) or "deepdive" in script.lower()):
            return words[0], script, False
    return None


def is_our_hook(entry):
    return hook_parts(entry) is not None


def gone_files(parts):
    """The files a hook of ours runs that are not there: its script, and its python."""
    python, script, guarded = parts
    gone = [] if os.path.isfile(script) else [script]
    if python and not (os.path.exists(python) if os.path.dirname(python) else shutil.which(python)):
        gone.append(python)
    return gone


def read_settings(path, lang="en"):
    """(settings, error text). A missing file is an empty settings object."""
    if not os.path.exists(path):
        return {}, None
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return None, say(lang, "settings_unreadable", path=path, e=e)
    if not isinstance(data, dict):
        return None, say(lang, "settings_not_object", path=path)
    return data, None


def write_settings(path, data):
    if os.path.exists(path) and not os.path.exists(path + BACKUP_SUFFIX):
        shutil.copy2(path, path + BACKUP_SUFFIX)  # keep one copy of the file as it was before the first change
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".deepdive-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def hook_groups(data, create):
    """The hooks.UserPromptSubmit array of the settings. None if the shape is unexpected."""
    hooks = data.get("hooks")
    if hooks is None:
        if not create:
            return []
        hooks = data["hooks"] = {}
    if not isinstance(hooks, dict):
        return None
    groups = hooks.get(HOOK_EVENT)
    if groups is None:
        if not create:
            return []
        groups = hooks[HOOK_EVENT] = []
    return groups if isinstance(groups, list) else None


def our_hooks(groups):
    return [h for g in groups if isinstance(g, dict) and isinstance(g.get("hooks"), list) for h in g["hooks"] if is_our_hook(h)]


def without_our_hooks(groups):
    """The groups with our hooks taken out. A group left with no hooks goes too; every other hook stays as it was."""
    kept = []
    for g in groups:
        if isinstance(g, dict) and isinstance(g.get("hooks"), list) and any(is_our_hook(h) for h in g["hooks"]):
            rest = [h for h in g["hooks"] if not is_our_hook(h)]
            if not rest:
                continue
            g = dict(g, hooks=rest)
        kept.append(g)
    return kept


def add_hook(path, command, dry=False, lang="en"):
    """Add our hook. An older or moved one of ours is replaced, so there is only ever one."""
    data, err = read_settings(path, lang)
    if err:
        return False, err
    groups = hook_groups(data, create=True)
    if groups is None:
        return False, say(lang, "hooks_shape", path=path)
    ours = our_hooks(groups)
    if [h.get("command") for h in ours] == [command]:
        return True, say(lang, "hook_exists", path=path)
    entry = {"hooks": [{"type": "command", "command": command, "timeout": 5}]}
    if ours:
        old = ", ".join(sorted(set(hook_parts(h)[1] for h in ours)))
        if dry:
            return True, say(lang, "dry_rehook", path=path, old=old)
        groups[:] = without_our_hooks(groups) + [entry]
        write_settings(path, data)
        return True, say(lang, "hook_replaced", path=path, old=old)
    note = say(lang, "hook_note", event=HOOK_EVENT, n=len(groups)) if groups else ""
    if dry:
        return True, say(lang, "dry_hook", path=path, note=note)
    groups.append(entry)
    write_settings(path, data)
    return True, say(lang, "hook_added", path=path, note=note)


def remove_hook(path, dry=False, lang="en"):
    """Remove only our hook. (True, None) when there is nothing to remove."""
    if not os.path.exists(path):
        return True, None
    data, err = read_settings(path, lang)
    if err:
        return False, err
    groups = hook_groups(data, create=False)
    if not groups or not our_hooks(groups):
        return True, None
    if dry:
        return True, say(lang, "dry_unhook", path=path)
    kept = without_our_hooks(groups)
    hooks = data["hooks"]
    if kept:
        hooks[HOOK_EVENT] = kept
    else:
        del hooks[HOOK_EVENT]
        if not hooks:
            del data["hooks"]
    write_settings(path, data)
    return True, say(lang, "hook_removed", path=path)


# ---- is it on? ----


def has_text(doc):
    """Is the always-on text (in either language) pasted into the instruction file (CLAUDE.md · AGENTS.md)?"""
    if not doc or not os.path.isfile(doc):
        return False
    try:
        with open(doc, encoding="utf-8-sig", errors="replace") as f:
            text = f.read()
    except OSError:
        return False
    return any(mark in text for mark in ALWAYS_ON_MARKS)


def hook_entries(settings):
    """(python, script, guarded) for each deepdive hook in a settings file. Empty if there is none."""
    if not settings or not os.path.exists(settings):
        return []
    data, err = read_settings(settings)
    if err:
        return []
    return [hook_parts(h) for h in our_hooks(hook_groups(data, create=False) or [])]


def claude_plugins(base):
    """deepdive plugins installed and enabled in a Claude Code config folder: {"deepdive@deepdive-skill": "en", ...}.

    Claude Code 2.1.325 records an install in two places: `enabledPlugins` in settings.json, and
    plugins/installed_plugins.json. Both must agree. Project-scope installs are not looked at.
    """
    data, err = read_settings(os.path.join(base, "settings.json"))
    enabled = data.get("enabledPlugins") if isinstance(data, dict) else None
    if not isinstance(enabled, dict):
        return {}
    installed, err = read_settings(os.path.join(base, "plugins", "installed_plugins.json"))
    installed = installed.get("plugins") if isinstance(installed, dict) else None
    if not isinstance(installed, dict):
        return {}
    found = {}
    for key, on in enabled.items():
        name = str(key).split("@", 1)[0]
        if on is True and name in PLUGIN_NAMES and installed.get(key):
            found[key] = PLUGIN_NAMES[name]
    return found


def codex_plugins(base):
    """deepdive plugins installed and enabled in a Codex home: {"deepdive@deepdive-skill": "en", ...}.

    Codex CLI 0.153.4 writes `[plugins."<name>@<marketplace>"]` with `enabled = true` to config.toml and
    keeps the files under plugins/cache/<marketplace>/<name>/. Both must be there.
    """
    try:
        with open(os.path.join(base, "config.toml"), encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except OSError:
        return {}
    found, current = {}, None
    for line in lines:
        text = line.strip()
        if text.startswith("["):
            m = CODEX_PLUGIN_TABLE.match(text)
            current = m if m and m.group(2) in PLUGIN_NAMES else None
        elif current and re.match(r"^enabled\s*=\s*true\s*(?:#.*)?$", text):
            if os.path.isdir(os.path.join(base, "plugins", "cache", current.group(3), current.group(2))):
                found[current.group(1)] = PLUGIN_NAMES[current.group(2)]
    return found


def plugins_for(dst, doc, settings):
    """The deepdive plugins that serve the same tool as this place (user-level places only)."""
    if settings is not None and os.path.basename(settings) == "settings.json":
        return claude_plugins(os.path.dirname(settings))
    if settings is None and doc and os.path.basename(doc) == "AGENTS.md":
        return codex_plugins(os.path.dirname(os.path.dirname(dst)))
    return {}


def installed_edition(dst):
    """Which edition sits in a skills folder: "ko" if the description of SKILL.md is in Korean, else "en". None if missing."""
    try:
        with open(os.path.join(dst, "SKILL.md"), encoding="utf-8", errors="replace") as f:
            head = f.read(4096)
    except OSError:
        return None
    m = re.search(r"^description:(.*)$", head, re.M)
    return "ko" if HANGUL.search(m.group(1) if m else head) else "en"


def status_line(label, dst, doc, settings, lang=None, plugins=None):
    """(on for every request?, one line for a person). Claude Code needs the hook or the text; Codex needs the text.

    A Claude Code plugin brings its own hook. A Codex plugin brings no hook, so Codex still needs the text.
    """
    lang = pick_lang(lang)
    plugins = plugins or {}
    placed = os.path.isfile(os.path.join(dst, "SKILL.md"))
    parts = []
    if placed or not plugins:
        parts.append(say(lang, "skill_yes" if placed else "skill_no"))
    if plugins:
        parts.append(say(lang, "plugin_yes", names=", ".join(sorted(plugins))))
    if doc is None:  # an extra target: this script does not know what turns it on
        return placed, "%s: %s" % (label, " · ".join(parts))
    hooks = hook_entries(settings) if settings is not None else []
    dead = [h for h in hooks if gone_files(h)]
    hooked = len(dead) < len(hooks)
    plugin_hook = settings is not None and bool(plugins)
    if settings is not None:
        if hooked or plugin_hook or not dead:
            parts.append(say(lang, "hook_yes" if hooked else ("hook_plugin" if plugin_hook else "hook_no")))
        if dead:
            parts.append(say(lang, "hook_gone", path=", ".join(f for h in dead for f in gone_files(h))))
    texted = has_text(doc)
    parts.append(say(lang, "text_yes" if texted else "text_no"))
    blocking = any(not h[2] for h in dead)  # the 0.1.0 form: python exits 2 there, and Claude Code blocks the prompt
    on = (placed or bool(plugins)) and (hooked or plugin_hook or texted) and not blocking
    return on, "%s: %s → %s" % (label, " · ".join(parts), say(lang, "on" if on else "off"))


def report_status(found, out, lang="en"):
    """Show the status of each place and what is left to do. True when everything is on and no hook of ours is broken."""
    out(say(lang, "status_head"))
    todo, notes, all_on, broken = [], [], True, False
    for label, dst, doc, settings in found:
        plugins = plugins_for(dst, doc, settings)
        on, line = status_line(label, dst, doc, settings, lang, plugins)
        out("  " + line)
        all_on = all_on and on
        placed = os.path.isfile(os.path.join(dst, "SKILL.md"))
        if placed and plugins:
            notes.append(say(lang, "twice", label=label))
        edition = installed_edition(dst) if placed else None
        if edition and edition != lang:
            notes.append(say(lang, "edition_note", label=label, installed=say(lang, "ed_" + edition), wanted=say(lang, "ed_" + lang), code=lang))
        hooks = hook_entries(settings) if settings is not None else []
        dead = [h for h in hooks if gone_files(h)]
        if any(not h[2] and h not in dead for h in hooks):  # the 0.1.0 form, still working
            notes.append(say(lang, "old_hook", label=label, settings=settings))
        if dead:  # a to-do even where something else turns the skill on
            blocking = any(not h[2] for h in dead)
            gone = ", ".join(f for h in dead for f in gone_files(h))
            todo.append(say(lang, "todo_rehook_blocking" if blocking else "todo_rehook", label=label, path=gone, settings=settings))
            broken = True
        if doc is None or on or dead:
            continue
        if not placed and not plugins:
            todo.append(say(lang, "todo_skill", label=label))
        elif settings is not None:
            todo.append(say(lang, "todo_hook_or_text", label=label, snippet=SNIPPETS[lang], doc=doc))
        else:
            todo.append(say(lang, "todo_text", label=label, snippet=SNIPPETS[lang], doc=doc))
    for note in notes:
        out("  " + note)
    if todo:
        out(say(lang, "todo_head" if not all_on else "todo_head_plain"))
        for item in todo:
            out("  " + item)
    out(say(lang, "other_config"))
    out(say(lang, "cannot_know"))
    return all_on and not broken


# ---- where to install ----


def targets(args, env, lang="en"):
    """A list of (label, where the skill goes, the instruction file for the pasted text, the settings file for the hook), and notes on what was skipped."""
    found, skipped = [], []
    if args.project:
        root = os.path.abspath(os.path.expanduser(args.project))
        if not os.path.isdir(root):
            skipped.append(say(lang, "no_project", root=root))
        else:
            found.append((
                say(lang, "label_cc_project"),
                os.path.join(root, ".claude", "skills", NAME),
                os.path.join(root, "CLAUDE.md"),
                os.path.join(root, ".claude", "settings.local.json"),
            ))
            found.append((say(lang, "label_codex_project"), os.path.join(root, ".agents", "skills", NAME), os.path.join(root, "AGENTS.md"), None))
    else:
        home = env.get("HOME") or os.path.expanduser("~")
        claude = env.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
        codex = env.get("CODEX_HOME") or os.path.join(home, ".codex")
        for label, base, doc, settings in (
            ("Claude Code", claude, "CLAUDE.md", "settings.json"),
            ("Codex", codex, "AGENTS.md", None),
        ):
            if os.path.isdir(base):
                found.append((
                    label,
                    os.path.join(base, "skills", NAME),
                    os.path.join(base, doc),
                    os.path.join(base, settings) if settings else None,
                ))
            else:
                skipped.append(say(lang, "no_config", label=label, base=base))
    for extra in args.target or []:
        found.append((say(lang, "label_extra"), os.path.join(os.path.abspath(os.path.expanduser(extra)), NAME), None, None))
    return found, skipped


def main(argv=None, env=None, out=print):
    env = os.environ if env is None else env
    parser = argparse.ArgumentParser(description="Install the deepdive skill for Claude Code and Codex.")
    parser.add_argument("--lang", choices=LANGS, help="edition to install and language to talk in: en or ko (default: $DEEPDIVE_LANG, else en)")
    parser.add_argument("--dry-run", action="store_true", help="only show what would be done")
    parser.add_argument("--copy", action="store_true", help="copy instead of linking")
    parser.add_argument("--hook", action="store_true", help="also add the per-request hook to Claude Code's settings")
    parser.add_argument("--project", help="install into this project folder")
    parser.add_argument("--target", action="append", help="also install into this skills folder (repeatable)")
    parser.add_argument("--uninstall", action="store_true", help="remove what this script installed (skill and hook)")
    parser.add_argument("--check", action="store_true", help="change nothing; show per place whether the skill is on for every request")
    args = parser.parse_args(argv)
    lang = pick_lang(args.lang, env)
    source = SOURCES[lang]

    if not os.path.isfile(os.path.join(source, "SKILL.md")):
        out(say(lang, "no_skill_source", src=source))
        return 2

    found, skipped = targets(args, env, lang)
    for note in skipped:
        out(note)
    if not found:
        out(say(lang, "no_target"))
        return 1
    if args.check:
        return 0 if report_status(found, out, lang) else 1

    # If the project folder that was named does not exist, end as a failure even if other places were installed.
    ok_all = not (args.project and not os.path.isdir(os.path.expanduser(args.project)))
    docs = []
    for label, dst, doc, settings in found:
        if args.uninstall:
            ok, message = remove(source, dst, dry=args.dry_run, lang=lang)
        else:
            ok, message = place(source, dst, copy=args.copy, dry=args.dry_run, lang=lang)
            if ok and doc:
                docs.append(doc)
        ok_all = ok_all and ok
        out("%s: %s" % (label, message))
        if settings and args.uninstall:
            ok, message = remove_hook(settings, dry=args.dry_run, lang=lang)
        elif settings and args.hook:
            ok, message = add_hook(settings, hook_command(env, lang), dry=args.dry_run, lang=lang)
        else:
            ok, message = True, None
        ok_all = ok_all and ok
        if message:
            out("%s: %s" % (label, message))

    if args.hook and not args.uninstall:
        out(say(lang, "codex_no_hook"))
    if args.uninstall:
        out("")
        out(say(lang, "uninstall_note"))
    elif args.dry_run:
        if docs:
            out("")
            out(say(lang, "dry_after"))
    else:
        out("")
        report_status(found, out, lang)
    return 0 if ok_all else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
