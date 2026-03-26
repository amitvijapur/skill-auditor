---
name: skill-auditor
description: "Evaluate a specific candidate skill against your installed library to check for redundancy, routing conflicts, and trigger collisions before installing it. Also audits your existing skill library for overlaps. This is NOT for discovering/finding new skills (use skill-lookup) or creating/editing skills (use skill-creator). Triggers: 'check this skill for overlaps', 'audit my skills', 'do I already have something like this', 'will this conflict', 'review before installing', 'clean up my skills', 'skill health check', 'compare this against my skills'. Also triggers when the user pastes or references a SKILL.md or .skill file they are evaluating."
---

# Skill Auditor

Prevent redundancy, resolve routing conflicts, and keep the skill library clean.

## Overview

This skill compares a candidate against every installed skill and produces an actionable verdict: install, install with changes, merge, or skip. It uses a two-pass approach — a fast description-level scan first, then a deep dive into the full SKILL.md body of any skill that looks like a potential overlap.

**Boundary note**: this skill evaluates and compares — it does not discover skills (that is `skill-lookup`) or create/edit them (that is `skill-creator`). If the audit recommends description rewrites, present them to the user but suggest using `skill-creator` for the actual editing and testing.

---

## Step 1: Receive the Candidate

Accept the candidate in one of three ways:

- **Pasted content**: the user pastes the full SKILL.md (or name + description) into chat.
- **File path**: the user gives a path to a SKILL.md on disk. Read it with the `view` tool.
- **Packaged .skill file**: if the user provides a `.skill` file, it is a zip archive. Unzip it to a temp directory first, then read the SKILL.md inside:
  ```bash
  unzip candidate.skill -d /tmp/candidate-skill/
  ```

Extract the candidate's **name**, **description**, and any **trigger phrases or "When to Use" context** from the frontmatter and body.

---

## Step 2: Scan Installed Skills

Run the scan script to get the full inventory. The script lives alongside this SKILL.md:

```bash
python3 "$(dirname "<path-to-this-SKILL.md>")/scripts/scan_skills.py" --json --full
```

The `--full` flag includes a `body_summary` field extracted from each skill's body (prioritising "When to Use" sections), giving more signal for the comparison.

The script auto-detects the environment:
- **Claude.ai / Cowork**: scans `/mnt/skills/{user,public,examples}/`
- **Claude Code**: scans `~/.claude/skills/` (global) and `.claude/skills/` (project-local)

Each entry includes: `name`, `description`, `category` (user/public/example), `path`, `source`, and optionally `body_summary`.

---

## Step 3: Compare — Two-Pass Approach

### Pass 1: Description-level scan (all skills)

For every installed skill, do a quick comparison using only the `description` and `body_summary` fields. Score each across three dimensions:

**A. Functional Overlap** — does the candidate solve the same problem?
- Consider: core purpose, input/output types, scope (subset vs partial overlap vs distinct).
- Rate: **None** / **Partial** / **High** / **Duplicate**

**B. Trigger Collision** — would the same user prompt activate both?
- Consider: shared keywords, overlapping "when to use" contexts, ambiguous phrasings.
- Rate: **None** / **Low** / **Medium** / **High**

**C. Routing Clarity** — can Claude reliably pick the right one?
- Consider: distinctness of descriptions, clear boundary markers (file types, commands, domain terms).
- Rate: **Clear** / **Mostly Clear** / **Ambiguous** / **Conflicting**

Filter: keep any skill that scored **Partial or above** on Functional Overlap, or **Medium or above** on Trigger Collision. Discard the rest — they are clean.

### Pass 2: Deep read (flagged skills only)

For each skill that survived Pass 1, read its full SKILL.md using the `view` tool at the path from the scan output. This gives the complete picture — trigger tables, scope boundaries, edge cases, examples.

Re-evaluate the three dimensions with the full context. This often changes the score — a skill that looked like a partial overlap from the description alone may turn out to be clearly distinct once you see its scope and boundaries.

### Priority weighting

User skills compete directly for routing — they are the highest priority for collision analysis. Public and example skills are less likely to cause real-world routing confusion (Claude tends to prefer user skills), so weight them lower in the final recommendation. Still flag them, but note the reduced risk.

---

## Step 4: Produce the Report

### Quick Verdict (default)

```
SKILL AUDIT: [candidate name]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Verdict: ✅ INSTALL / ⚠️ INSTALL WITH CHANGES / 🔀 MERGE / ❌ SKIP

[One-line reason]

Closest existing skill(s): [name(s)] — [overlap level]
Trigger collisions: [none / list affected skills]
```

If zero overlaps, keep it short — confirm safe to install and note what it adds to the library.

### Detailed Report (when user says "detailed", "full report", "tell me more", etc.)

Expand with:

1. **Overlap Matrix** — table of every skill that scored Partial or above:

   | Existing Skill | Category | Functional Overlap | Trigger Collision | Routing Clarity |
   |---|---|---|---|---|
   | content-research-writer | user | Partial | Medium | Mostly Clear |

2. **Collision Analysis** — for each flagged pair, provide:
   - A concrete example prompt that would confuse routing
   - Which skill should win and why
   - How to resolve the ambiguity (description tweak, scope note, etc.)

3. **Recommendation** — one of:
   - **Install as-is**: no meaningful overlap.
   - **Install with trigger refinement**: provide exact suggested rewrites for the candidate's description.
   - **Merge**: name which existing skill to fold into and sketch how.
   - **Skip**: an existing skill already covers this fully.

4. **Existing Skill Improvements** — if the audit revealed any existing skill descriptions that are vague, overlapping with each other, or could be sharpened for better routing, list them with suggested rewrites. This is a health check on the whole library, valuable even when the candidate itself is fine.

### Worked Example

Suppose the candidate is a skill called `web-researcher` with description: "Research topics on the web, synthesise findings, and produce summaries."

Pass 1 would flag:
- `content-research-writer` (user) — Partial overlap, Medium trigger collision
- `research-to-essay` (user) — Partial overlap, Medium trigger collision
- `market-research` (user) — Low overlap, Low trigger collision

Pass 2 deep read might reveal:
- `content-research-writer` focuses on iterative writing with hooks and outlines — research is a means, not the end product. Routing clarity: Mostly Clear once you see the full scope.
- `research-to-essay` is specifically about Substack/LinkedIn posts with citation management. Clear boundary.
- `market-research` is domain-specific (markets, competitors, audiences). Clear boundary.

Verdict: ⚠️ INSTALL WITH CHANGES — refine the candidate description to emphasise that it handles general-purpose research (not writing-focused, not market-specific) to avoid routing confusion with the three flagged skills.

---

## Library Health Check Mode

If the user asks to audit their existing library without a candidate (e.g. "clean up my skills", "are any of my skills overlapping", "skill health check"):

1. Run the scan with `--json --full`
2. Do a pairwise comparison of all **user** skills only (public/example skills are managed by the system)
3. Flag any pairs with Partial+ overlap or Medium+ trigger collision
4. For each flagged pair, recommend: sharpen descriptions, merge, or accept the overlap with a note on routing boundaries
5. Present as a library health report

---

## Edge Cases

- **Candidate has no frontmatter**: ask the user for the name and a brief description, then proceed.
- **Very large skill library (30+)**: the two-pass approach already handles this — Pass 1 is cheap and only Pass 2 reads full files, so it scales fine.
- **Candidate overlaps with a public/system skill**: public skills cannot be edited, so recommendations should focus on the candidate's description or whether to install at all.
- **Multiple candidates at once**: process them sequentially, noting if the candidates themselves overlap with each other.
