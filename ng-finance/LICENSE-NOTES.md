# Licence notes

## Source
- Template: Anthropic `knowledge-work-plugins`, folder `finance/` (plugin.json version 1.3.0).
- Repository: https://github.com/anthropics/knowledge-work-plugins
- Commit checked: `bc8f6922cfeea215a202cdcc9f0d299a990889a8` (20 Oct 2026), re-cloned 2026-10-21.
- Licence file: `finance/LICENSE`, Apache License, Version 2.0, January 2004. No `NOTICE` file in `finance/`.
- `LICENSE` in this folder is a byte-for-byte copy of `finance/LICENSE` at that commit (11,358 bytes, SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`).
- The repository's root `LICENSE` has about 10 lines of unrelated text appended after the Apache appendix. It was not used; the `finance/LICENSE` copy is clean.

## Terms that apply (Apache 2.0)
- Copying, modifying and redistributing are allowed, in source or object form, for any purpose, including commercial (s.2).
- Redistribution must include a copy of the licence (s.4(a)).
- Modified files must carry a prominent notice that they were changed (s.4(b)).
- Copyright, patent, trademark and attribution notices from the source must be kept (s.4(c)).
- No `NOTICE` file exists, so s.4(d) has nothing to carry forward.
- Our own changes may carry our own copyright and licence terms (s.4, last paragraph).
- No trademark rights are granted: do not use Anthropic's name or marks except to describe the origin (s.6).
- Provided "as is", with no warranty (s.7) and no liability (s.8).

## What was copied

| Date | From `finance/` | To `ng-finance/` | How |
|---|---|---|---|
| 2026-10-21 | `LICENSE` | `LICENSE` | Verbatim |
| 2026-10-21 | Layout (`.claude-plugin/plugin.json`, `README.md`, `CONNECTORS.md`, `.mcp.json`, `skills/<name>/SKILL.md`) | Same layout | Structure only, no text copied |
| 2026-10-21 | Conventions: skill frontmatter (`name`, `description`, `argument-hint`, `user-invocable`), disclaimer line, `~~category` placeholders, README section order | All skill stubs, `README.md`, `CONNECTORS.md` | Conventions only; all wording is new |

`.mcp.json` from `finance/` was not copied. Ours is empty.

## Rule for later steps
When text from a Finance skill is adapted (planned: `reconciliation`, `close-management`, `financial-statements`), add a row above, and put this line under the skill's heading:

> Adapted from Anthropic's finance plugin (`finance/skills/<name>/SKILL.md`, knowledge-work-plugins commit `bc8f692`, Apache License 2.0). Modified for Nigerian law and practice.
