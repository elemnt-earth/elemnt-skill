#!/usr/bin/env python3
"""Build and check the elemnt plugin.

  python3 scripts/build.py          build dist/SKILL.cowork.md and run the checks
  python3 scripts/build.py --check  checks only (used by tests and CI)

What it does:
  1. Reads the plugin skill (plugins/elemnt/skills/elemnt/SKILL.md) and the client
     (plugins/elemnt/skills/elemnt/elemnt.py).
  2. Copies both to skills/elemnt/ (the standard Agent Skills location) and writes dist/SKILL.cowork.md: the same skill with the client appended verbatim as
     section 11, for pasting into a Cowork skill or copying by hand.
  3. Checks that every version surface agrees (elemnt.py __version__, plugin.json,
     marketplace.json, the "expect" line in SKILL.md, the top CHANGELOG entry) and that
     no file contains an em dash or an en dash.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "elemnt"
SKILL = PLUGIN / "skills" / "elemnt" / "SKILL.md"
CLIENT = PLUGIN / "skills" / "elemnt" / "elemnt.py"
DIST = ROOT / "dist" / "SKILL.cowork.md"
PORTABLE = ROOT / "skills" / "elemnt"          # generated copy at the standard Agent Skills location
GEMINI = ROOT / "gemini-extension.json"

SECTION_11 = """
## 11. Client (`elemnt.py`)

This is the Cowork build: the client is embedded here so a pasted skill is self-contained. Write it verbatim to `~/.config/elemnt/elemnt.py` when section 1 says so. Stdlib only, Python 3.8+. Field names in presign and job-output responses are inferred, so if a live response differs, fix the helper, not the user's data.

```python
"""


def version_of_client():
    m = re.search(r'^__version__ = "([^"]+)"', CLIENT.read_text(), re.M)
    return m.group(1) if m else None


def build():
    head = SKILL.read_text().rstrip() + "\n"
    DIST.parent.mkdir(parents=True, exist_ok=True)
    DIST.write_text(head + SECTION_11 + CLIENT.read_text() + "```\n")
    # the same skill at skills/elemnt/, where the skills CLI, Gemini CLI extensions and other agents look
    PORTABLE.mkdir(parents=True, exist_ok=True)
    (PORTABLE / "SKILL.md").write_text(SKILL.read_text())
    (PORTABLE / "elemnt.py").write_text(CLIENT.read_text())
    return DIST


def check():
    problems = []
    v = version_of_client()
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(p for p in market["plugins"] if p["name"] == "elemnt")
    skill = SKILL.read_text()
    changelog = (ROOT / "CHANGELOG.md").read_text()
    top = re.search(r"^## (\S+)", changelog, re.M)
    surfaces = {
        "elemnt.py __version__": v,
        "plugin.json version": plugin.get("version"),
        "marketplace.json entry version": entry.get("version"),
        "marketplace.json metadata.version": market.get("metadata", {}).get("version"),
        "SKILL.md expect line": (re.search(r"# expect (\S+)", skill) or [None, None])[1],
        "SKILL.md section 1 version": (re.search(r"`elemnt\.py`, version (\d+\.\d+\.\d+)", skill) or [None, None])[1],
        "CHANGELOG top entry": top.group(1) if top else None,
        "gemini-extension.json version": json.loads(GEMINI.read_text()).get("version") if GEMINI.exists() else v,
    }
    if len(set(surfaces.values())) != 1:
        problems.append("version surfaces disagree: " + json.dumps(surfaces, indent=2))
    if plugin["name"] != entry["name"]:
        problems.append("plugin.json name and marketplace entry name differ")
    if DIST.exists():
        body = DIST.read_text()
        embedded = body.split("```python\n", 1)[1].rsplit("```", 1)[0]
        if embedded != CLIENT.read_text():
            problems.append("dist/SKILL.cowork.md embeds a client that differs from elemnt.py (rebuild)")
        if not body.startswith(skill.rstrip()):
            problems.append("dist/SKILL.cowork.md head differs from SKILL.md (rebuild)")
    for name, src in (("SKILL.md", SKILL), ("elemnt.py", CLIENT)):
        copy = PORTABLE / name
        if not copy.exists() or copy.read_text() != src.read_text():
            problems.append(f"skills/elemnt/{name} is missing or differs from the plugin source (rebuild)")
    extra = [ROOT / n for n in ("AGENTS.md", "GEMINI.md") if (ROOT / n).exists()]
    for p in [SKILL, CLIENT, ROOT / "README.md", ROOT / "CHANGELOG.md", PLUGIN / "commands" / "elemnt.md"] + extra + ([DIST] if DIST.exists() else []):
        txt = p.read_text()
        for ch, name in (("—", "em dash"), ("–", "en dash")):
            if ch in txt:
                line = txt[: txt.index(ch)].count("\n") + 1
                problems.append(f"{p.relative_to(ROOT)}:{line} contains an {name}")
    return problems


def main():
    if "--check" not in sys.argv:
        out = build()
        print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes)")
    problems = check()
    for p in problems:
        print("FAIL:", p)
    if problems:
        sys.exit(1)
    print(f"ok: version {version_of_client()} consistent, no dashes")


if __name__ == "__main__":
    main()
