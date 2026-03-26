#!/usr/bin/env python3
"""
scan_skills.py — Extract metadata from all installed SKILL.md files.

Works across environments:
  - Claude.ai / Cowork:  scans /mnt/skills/{user,public,examples}/
  - Claude Code:          scans ~/.claude/skills/, .claude/skills/ (project-local),
                          and /mnt/skills/ if present

Usage:
  python3 scripts/scan_skills.py                    # auto-detect environment
  python3 scripts/scan_skills.py --paths /my/skills  # explicit extra paths
  python3 scripts/scan_skills.py --json              # JSON output for piping
  python3 scripts/scan_skills.py --full              # include body_summary field
"""

import argparse
import json
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Environment detection
# ---------------------------------------------------------------------------

def find_skill_roots() -> list[Path]:
    """Auto-detect all directories that may contain skills."""
    roots = []

    # Claude.ai / Cowork paths
    for sub in ("user", "public", "examples"):
        p = Path(f"/mnt/skills/{sub}")
        if p.is_dir():
            roots.append(p)

    # Claude Code — global skills
    home = Path.home()
    claude_global = home / ".claude" / "skills"
    if claude_global.is_dir():
        roots.append(claude_global)

    # Claude Code — project-local skills
    cwd = Path.cwd()
    project_local = cwd / ".claude" / "skills"
    if project_local.is_dir() and project_local.resolve() != claude_global.resolve():
        roots.append(project_local)

    return roots


# ---------------------------------------------------------------------------
# YAML frontmatter parsing (no pyyaml dependency)
# ---------------------------------------------------------------------------

def _extract_yaml_value(frontmatter: str, key: str) -> str | None:
    """
    Extract a value for `key` from YAML frontmatter text.

    Handles:
      - Single-line unquoted:    name: my-skill
      - Single-line quoted:      description: "some text"
      - Multi-line quoted:       description: "line one
                                   continued here"
    """
    # Try double-quoted value first (handles multi-line and escaped quotes)
    pattern_dq = rf'^{key}:\s*"((?:[^"\\]|\\.)*)"\s*$'
    match = re.search(pattern_dq, frontmatter, re.MULTILINE | re.DOTALL)
    if match:
        val = match.group(1)
        val = val.replace('\\"', '"').replace("\\'", "'")
        return re.sub(r"\s+", " ", val).strip()

    # Single-quoted
    pattern_sq = rf"^{key}:\s*'((?:[^'\\]|\\.)*)'\s*$"
    match = re.search(pattern_sq, frontmatter, re.MULTILINE | re.DOTALL)
    if match:
        val = match.group(1)
        val = val.replace("\\'", "'")
        return re.sub(r"\s+", " ", val).strip()

    # Unquoted single-line
    pattern_bare = rf"^{key}:\s*(.+)$"
    match = re.search(pattern_bare, frontmatter, re.MULTILINE)
    if match:
        return match.group(1).strip()

    return None


def parse_frontmatter(skill_md_path: Path) -> dict | None:
    """Extract YAML frontmatter fields from a SKILL.md file."""
    try:
        text = skill_md_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        print(f"  [warn] Could not read {skill_md_path}: {e}", file=sys.stderr)
        return None

    match = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not match:
        print(f"  [warn] No frontmatter found in {skill_md_path}", file=sys.stderr)
        return None

    fm = match.group(1)
    name = _extract_yaml_value(fm, "name")
    if not name:
        print(f"  [warn] No 'name' field in {skill_md_path}", file=sys.stderr)
        return None

    description = _extract_yaml_value(fm, "description") or ""

    return {"name": name, "description": description, "_full_text": text}


# ---------------------------------------------------------------------------
# Body summary extraction
# ---------------------------------------------------------------------------

def extract_body_summary(full_text: str, max_chars: int = 300) -> str:
    """
    Pull a useful summary from the SKILL.md body (after frontmatter).

    Prioritises a "When to Use" / "Triggers" section if one exists,
    otherwise takes the first non-heading paragraph.
    """
    # Strip frontmatter
    body = re.sub(r"^---.*?---\s*", "", full_text, count=1, flags=re.DOTALL)
    # Strip the top-level heading
    body = re.sub(r"^#\s+.+\n*", "", body, count=1).strip()

    if not body:
        return ""

    # Look for a "When to Use" / "Triggers" section
    section_match = re.search(
        r"##\s*(?:When\s+to\s+Use|Triggers?|Use\s+[Ww]hen)\s*\n(.*?)(?=\n##|\Z)",
        body,
        re.DOTALL | re.IGNORECASE,
    )
    if section_match:
        text = section_match.group(1).strip()
    else:
        # Take the first paragraph
        paras = re.split(r"\n\s*\n", body)
        text = next(
            (p.strip() for p in paras if p.strip() and not p.strip().startswith("#")),
            "",
        )

    # Clean markdown formatting
    text = re.sub(r"\*\*|__", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\s+", " ", text)

    if len(text) > max_chars:
        text = text[: max_chars - 3] + "..."

    return text


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------

def scan_all_skills(
    extra_paths: list[str] | None = None,
    include_body: bool = False,
) -> list[dict]:
    """Scan all skill roots and return a list of skill metadata dicts."""
    roots = find_skill_roots()

    if extra_paths:
        for p in extra_paths:
            path = Path(p)
            if path.is_dir():
                roots.append(path)
            else:
                print(
                    f"  [warn] Path does not exist or is not a directory: {p}",
                    file=sys.stderr,
                )

    if not roots:
        print("[warn] No skill directories found.", file=sys.stderr)
        return []

    seen_names: set[str] = set()
    skills: list[dict] = []

    def categorise(root: Path) -> str:
        root_str = str(root)
        if "/user" in root_str or "/.claude/" in root_str:
            return "user"
        elif "/public" in root_str:
            return "public"
        elif "/examples" in root_str:
            return "example"
        return "unknown"

    for root in roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            skill_md = child / "SKILL.md"
            if not skill_md.is_file():
                continue
            meta = parse_frontmatter(skill_md)
            if not meta:
                continue
            if meta["name"] in seen_names:
                continue

            seen_names.add(meta["name"])
            entry = {
                "name": meta["name"],
                "description": meta["description"],
                "category": categorise(root),
                "path": str(skill_md),
                "source": str(root),
            }
            if include_body:
                entry["body_summary"] = extract_body_summary(meta["_full_text"])

            skills.append(entry)

    return skills


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Scan installed skills and extract metadata",
    )
    parser.add_argument(
        "--paths", nargs="*", help="Additional directories to scan",
    )
    parser.add_argument(
        "--json", action="store_true", help="Output as JSON",
    )
    parser.add_argument(
        "--full", action="store_true",
        help="Include body_summary extracted from each SKILL.md body",
    )
    args = parser.parse_args()

    skills = scan_all_skills(args.paths, include_body=args.full)

    if args.json:
        print(json.dumps(skills, indent=2))
    else:
        print(f"Found {len(skills)} installed skills:\n")
        for s in skills:
            print(f"  [{s['name']}]  ({s['category']})")
            print(f"    Source: {s['source']}")
            desc = s.get("description", "(no description)")
            if len(desc) > 120:
                desc = desc[:117] + "..."
            print(f"    Description: {desc}")
            if s.get("body_summary"):
                bs = s["body_summary"]
                if len(bs) > 120:
                    bs = bs[:117] + "..."
                print(f"    Body hint: {bs}")
            print()


if __name__ == "__main__":
    main()
