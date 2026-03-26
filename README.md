# Skill Auditor

> Evaluate a candidate skill against your installed library to check for redundancy, routing conflicts and trigger collisions before installing it.

Got a new skill you want to install? Drop it in and Skill Auditor will tell you whether it's safe to install, needs tweaks, should be merged with an existing skill, or should be skipped entirely.

## What it does

Before you install a new Claude Code skill, Skill Auditor runs a two-pass comparison against every skill you already have:

1. **Pass 1 — fast scan**: compares descriptions and trigger phrases across all installed skills to flag potential overlaps
2. **Pass 2 — deep read**: for any flagged skills, reads the full SKILL.md to check scope boundaries, edge cases and routing clarity

It then produces a verdict: **install**, **install with changes**, **merge** or **skip** — with concrete reasoning and suggested fixes.

## Verdicts

| Verdict | Meaning |
|---------|---------|
| ✅ Install | No meaningful overlap — safe to add |
| ⚠️ Install with changes | Minor trigger collisions — install but tweak the description |
| 🔀 Merge | Significant overlap — fold into an existing skill |
| ❌ Skip | An existing skill already covers this fully |

## How to use

**Audit a candidate skill:**
```
Check this skill for overlaps: [paste SKILL.md or provide file path]
```

**Audit your whole library:**
```
Run a skill health check on my installed skills
```

**Get a detailed report:**
```
Audit this skill — give me the full report
```

## What it checks

For each comparison, Skill Auditor scores three dimensions:

- **Functional overlap** — does the candidate solve the same problem as an existing skill?
- **Trigger collision** — would the same user prompt activate both skills?
- **Routing clarity** — can Claude reliably pick the right one?

## Library health check

Run without a candidate to audit your existing skills against each other. Useful for finding skills that have drifted into overlapping territory or whose descriptions need sharpening.

## Includes

- `SKILL.md` — the skill definition
- `scripts/scan_skills.py` — Python scanner that auto-detects your environment (Claude.ai, Cowork, or Claude Code) and extracts metadata from all installed skills

## Installation

```bash
# Create the skill directory
mkdir -p ~/.claude/skills/skill-auditor

# Copy all files
cp -r SKILL.md scripts/ ~/.claude/skills/skill-auditor/
```

### Requirements

- Python 3.10+ (for the scan script)
- No external dependencies — uses only the standard library

## How it works

The scan script (`scripts/scan_skills.py`) auto-detects your environment:

- **Claude.ai / Cowork**: scans `/mnt/skills/{user,public,examples}/`
- **Claude Code**: scans `~/.claude/skills/` (global) and `.claude/skills/` (project-local)

It extracts frontmatter metadata and optionally a body summary from each SKILL.md, then the skill's comparison logic runs the two-pass analysis.

## Boundary note

This skill **evaluates and compares** — it does not discover new skills (use `skill-lookup` for that) or create/edit skills (use `skill-creator`). If the audit recommends description rewrites, it presents them but suggests using `skill-creator` for the actual editing.

## Contributing

Contributions welcome. Open a PR or issue.

## Licence

MIT
