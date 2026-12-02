#!/usr/bin/env python3
"""Add every top-level skill folder to .claude-plugin/marketplace.json.

Keeps the upstream marketplace's own plugins exactly as they are, and appends
one plugin per folder that has a SKILL.md and isn't already a plugin source.
Run from the repo root. Safe to run repeatedly.
"""
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(".")
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
GENERATED_TAG = "auto-added"  # keyword that marks plugins this script made


def frontmatter(skill_md: pathlib.Path) -> dict:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    try:
        _, fm, _ = text.split("---", 2)
        return yaml.safe_load(fm) or {}
    except (ValueError, yaml.YAMLError):
        return {}


def main() -> int:
    data = json.loads(MARKETPLACE.read_text(encoding="utf-8"))

    # Drop anything we generated on a previous run; rebuild from scratch.
    plugins = [p for p in data.get("plugins", [])
               if GENERATED_TAG not in p.get("keywords", [])]

    def norm(src: str) -> str:
        return src.strip().removeprefix("./").rstrip("/")

    taken_sources = {norm(p["source"]) for p in plugins if isinstance(p.get("source"), str)}
    taken_names = {p["name"] for p in plugins}

    added = []
    for skill_md in sorted(ROOT.glob("*/SKILL.md")):
        folder = skill_md.parent.name
        if folder.startswith(".") or folder in taken_sources:
            continue
        fm = frontmatter(skill_md)
        name = str(fm.get("name") or folder)
        if name in taken_names:
            continue
        desc = " ".join(str(fm.get("description") or f"The {name} skill.").split())
        plugins.append({
            "name": name,
            "source": f"./{folder}",
            "strict": False,
            "skills": ["./"],
            "description": desc,
            "keywords": [GENERATED_TAG],
            "category": "productivity",
        })
        taken_names.add(name)
        added.append(name)

    data["plugins"] = plugins
    MARKETPLACE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Upstream plugins kept: {len(plugins) - len(added)}; skills added: {', '.join(added) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
