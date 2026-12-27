"""Skill definitions, routing, links, subagents, plugin manifest, guard hook and installer."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

from helpers import Case, REPO

CORE = {"faceless-studio", "studio-research", "studio-design", "studio-produce", "studio-release", "studio-review"}
SPECIALISTS = {"studio-trends", "studio-strategy", "studio-branding", "studio-script", "studio-clipping",
               "studio-documentary", "studio-motion-graphics", "studio-3d", "studio-voice", "studio-sound-design",
               "studio-captions", "studio-asset-sourcing", "studio-quality"}
AGENTS = {"studio-reviewer", "studio-blind-viewer", "studio-researcher", "studio-fact-checker"}
SKILL_FIELDS = {"name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
                "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
                "background", "hooks", "paths", "shell", "metadata"}
AGENT_FIELDS = {"name", "description", "tools", "disallowedTools", "model", "skills", "memory", "effort",
                "isolation", "background", "color", "maxTurns"}  # fields a plugin-shipped agent may use
LINK = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]*)?\)")


def front(path):
    text = path.read_text(encoding="utf8")
    assert text.startswith("---\n"), f"{path} has no frontmatter"
    head, body = text[4:].split("\n---\n", 1)
    fields = {}
    for line in head.splitlines():
        assert re.match(r"^[A-Za-z_-]+: \S", line), f"{path}: unparseable frontmatter line {line!r}"
        key, value = line.split(": ", 1)
        value = value.strip()
        if value[:1] in "\"'":
            assert value[-1] == value[0], f"{path}: unbalanced quote in {key}"
            value = value[1:-1]
        else:
            # an unquoted YAML scalar must not contain these
            assert ": " not in value and " #" not in value and value[0] not in "[{>|*&!%@`", f"{path}: quote the {key} value"
        fields[key] = value
    return fields, body


class Skills(unittest.TestCase):
    skills = {p.parent.name: p for p in sorted((REPO / "skills").glob("*/SKILL.md"))}

    def test_inventory(self):
        self.assertEqual(set(self.skills), CORE | SPECIALISTS)

    def test_frontmatter(self):
        for name, path in self.skills.items():
            with self.subTest(skill=name):
                fields, body = front(path)
                self.assertEqual(fields["name"], name)
                self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertLessEqual(set(fields), SKILL_FIELDS)
                self.assertTrue(40 <= len(fields["description"]) <= 1024)
                self.assertLessEqual(len(fields["description"]) + len(fields.get("when_to_use", "")), 1536)
                self.assertIn("when_to_use", fields)
                self.assertNotIn("disable-model-invocation", fields)  # the orchestrator must be able to route to it
                self.assertLessEqual(len(body.splitlines()), 200, "keep SKILL.md light; move detail to references")
                self.assertGreater(len(body.split()), 120)

    def test_main_skill_stays_light_and_routes_everywhere(self):
        fields, body = front(self.skills["faceless-studio"])
        self.assertLessEqual(len(body.split()), 1100)
        for name in (CORE | SPECIALISTS) - {"faceless-studio"}:
            self.assertIn(f"`{name}`", body, f"orchestrator does not route to {name}")
        for agent in AGENTS:
            self.assertIn(f"`{agent}`", body)
        for stage in ("Discovery", "Niche research", "Strategy", "Creative direction", "Brand", "Pilot",
                      "Launch plan", "Channel setup", "Ongoing"):
            self.assertIn(stage, body)
        self.assertIn("$ARGUMENTS", body)
        self.assertIn("${CLAUDE_SKILL_DIR}/scripts", body)

    def test_every_skill_carries_the_rules(self):
        for name, path in self.skills.items():
            with self.subTest(skill=name):
                self.assertIn("references/rules.md", path.read_text())

    def test_relative_links_resolve(self):
        docs = [p for p in REPO.rglob("*.md") if ".git" not in p.parts and not any(part.startswith("tmp") for part in p.parts)]
        self.assertGreater(len(docs), 40)
        for doc in docs:
            for target in LINK.findall(doc.read_text(encoding="utf8")):
                if "://" in target or target.startswith("mailto:"):
                    continue
                with self.subTest(doc=str(doc.relative_to(REPO)), link=target):
                    self.assertTrue((doc.parent / target).exists(), f"broken link {target}")

    def test_tool_paths_in_skills_exist(self):
        tools = {p.name for p in (REPO / "skills/faceless-studio/scripts").glob("*.py")}
        for path in (REPO / "skills").rglob("*.md"):
            text = path.read_text()
            for script in re.findall(r"\$T/([a-z_]+\.py)|scripts/([a-z_]+\.py)", text):
                with self.subTest(doc=path.name, script=script):
                    self.assertIn(script[0] or script[1], tools)
            if "$T/" in text and path.name == "SKILL.md" and path.parent.name != "faceless-studio":
                self.assertIn("${CLAUDE_SKILL_DIR}/../faceless-studio/scripts", text, path)

    def test_documented_commands_exist(self):
        """Every studio.py subcommand named in the operations guide is real, and the reverse."""
        help_text = subprocess.run([sys.executable, "-B", str(REPO / "skills/faceless-studio/scripts/studio.py"), "--help"],
                                   capture_output=True, text=True).stdout
        real = set(re.search(r"\{([a-z,]+)\}", help_text).group(1).split(","))
        guide = (REPO / "skills/faceless-studio/references/operations.md").read_text()
        named = set(re.findall(r"^S ([a-z]+)", guide, re.M))
        self.assertEqual(named, real)

    def test_no_leftovers_from_other_hosts(self):
        banned = re.compile(r"\bCodex\b|ChatGPT|\$faceless-studio|\$studio-|openai\.yaml|\.agents/skills", re.I)
        # The Astra step runs through Codex, so only the files that explain or run it may name it.
        astra = {"astra.py", "astra-timing.md", "batch.md"}  # batch.md also covers handing a job over at a usage limit
        for path in list((REPO / "skills").rglob("*")) + list((REPO / "agents").glob("*.md")):
            if path.is_file() and path.name not in astra and path.suffix in (".md", ".py", ".json", ".html"):
                self.assertIsNone(banned.search(path.read_text(encoding="utf8")), path)

    def test_methods_registry(self):
        folder = REPO / "skills/studio-produce/references/methods"
        index = (folder / "README.md").read_text()
        cards = {p.stem for p in folder.glob("*.md")} - {"README", "_template"}
        self.assertGreaterEqual(len(cards), 13)
        for card in cards:
            self.assertIn(f"({card}.md)", index)
            text = (folder / f"{card}.md").read_text()
            for heading in ("**Cost.**", "**Rights.**", "**Contract.**"):
                self.assertIn(heading, text)
            skill = re.search(r"\*\*Skill that runs it\.\*\* `([a-z0-9-]+)`", text).group(1)
            self.assertIn(skill, self.skills)

    def test_agents(self):
        found = {p.stem: p for p in (REPO / "agents").glob("*.md")}
        self.assertEqual(set(found), AGENTS)
        for name, path in found.items():
            with self.subTest(agent=name):
                fields, body = front(path)
                self.assertEqual(fields["name"], name)
                self.assertLessEqual(set(fields), AGENT_FIELDS)
                self.assertGreater(len(fields["description"]), 60)
                self.assertGreater(len(body.split()), 100)
        reviewer = front(found["studio-reviewer"])[0]["tools"]
        self.assertNotIn("Write", reviewer)
        self.assertNotIn("Edit", reviewer)
        self.assertEqual(front(found["studio-blind-viewer"])[0]["tools"], "Read, Glob")

    def test_plugin_manifest(self):
        plugin = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
        market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(plugin["name"], "faceless-studio")
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])
        self.assertEqual(market["plugins"][0]["source"], "./")
        self.assertIn(f"## {plugin['version']}", (REPO / "CHANGELOG.md").read_text())
        hooks = json.loads((REPO / "hooks/hooks.json").read_text())
        entry = hooks["hooks"]["PreToolUse"][0]
        self.assertIn("Write", entry["matcher"])
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/guard.py", entry["hooks"][0]["command"])

    def test_repository_holds_no_runtime_data_or_media(self):
        tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True).stdout.split()
        media = [f for f in tracked if f.lower().endswith((".mp4", ".mov", ".wav", ".mp3", ".aiff", ".blend", ".env"))]
        self.assertEqual(media, [])
        self.assertFalse([f for f in tracked if "calendar.json" in f or "decisions.json" in f])
        secret = re.compile(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
        for name in tracked:
            path = REPO / name
            if path.suffix in (".png", ".jpg"):
                continue
            self.assertIsNone(secret.search(path.read_text(encoding="utf8", errors="ignore")), name)


class Guard(Case):
    def ask(self, path, cwd=None):
        event = dict(hook_event_name="PreToolUse", tool_name="Write", tool_input=dict(file_path=str(path)), cwd=str(cwd or self.base))
        proc = subprocess.run([sys.executable, "-B", str(REPO / "hooks/guard.py")], input=json.dumps(event),
                              capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"] if proc.stdout.strip() else "allow"

    def test_ledgers_are_protected_only_inside_a_workspace(self):
        self.tool("studio.py", "init", "alpha")
        ch = self.base / "data/alpha"
        for name in ("decisions.json", "calendar.json", "costs.json", "episodes/x-v1/qa.json", "episodes/x-v1/assets.json",
                     "pilot.json", "episodes/x-v1/astra/final-1.json"):
            self.assertEqual(self.ask(ch / name), "deny", name)
        self.assertEqual(self.ask("alpha/decisions.json", cwd=self.base / "data"), "deny")
        self.assertEqual(self.ask(self.base / "data/.studio-root"), "deny")
        for name in ("profile.json", "STYLE.md", "research/niches.md", "episodes/x-v1/script.txt"):
            self.assertEqual(self.ask(ch / name), "allow", name)
        self.assertEqual(self.ask(self.base / "elsewhere/decisions.json"), "allow")  # not a studio workspace
        self.assertEqual(self.ask(self.base / "new/.studio-root"), "deny")           # cannot fake a workspace

    def test_bad_input_never_blocks(self):
        proc = subprocess.run([sys.executable, "-B", str(REPO / "hooks/guard.py")], input="not json", capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stdout), (0, ""))


class Installer(Case):
    def run_install(self, *args, ok=True):
        proc = subprocess.run([sys.executable, "-B", str(REPO / "install.py"), *[str(a) for a in args]], capture_output=True, text=True)
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def test_link_install_is_safe_and_reversible(self):
        project = self.base / "project"
        project.mkdir()
        out = self.run_install(project)
        self.assertIn("19 skills, 4 subagents, linked", out)
        skill = project / ".claude/skills/faceless-studio"
        self.assertTrue(skill.is_symlink() and (skill / "SKILL.md").is_file() and (skill / "scripts/studio.py").is_file())
        self.assertTrue((project / ".claude/skills/studio-quality/../faceless-studio/scripts/verify.py").is_file())
        self.assertTrue((project / ".claude/agents/studio-reviewer.md").is_file())
        self.assertIn("0 added", self.run_install(project))
        self.assertIn("23 links removed", self.run_install(project, "--uninstall"))
        self.assertFalse(skill.exists())

    def test_never_overwrites(self):
        project = self.base / "project"
        mine = project / ".claude/skills/studio-voice"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("my own skill")
        self.assertIn("Already occupied, no changes made", self.run_install(project, ok=False))
        self.assertEqual((mine / "SKILL.md").read_text(), "my own skill")
        self.assertFalse((project / ".claude/skills/faceless-studio").exists())
        self.assertIn("existing project folder", self.run_install(self.base / "missing", ok=False))

    def test_copy_install_stands_alone(self):
        project = self.base / "project"
        project.mkdir()
        self.assertIn("copied", self.run_install(project, "--copy"))
        tool = project / ".claude/skills/faceless-studio/scripts/studio.py"
        self.assertTrue(tool.is_file() and not tool.is_symlink())
        proc = subprocess.run([sys.executable, "-B", str(tool), "--root", str(self.base / "data"), "init", "alpha"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
