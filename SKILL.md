---
name: done-auditor
description: Verify that project work is genuinely complete, gather acceptance and test evidence, and keep ARCHITECTURE.md, DECISIONS.md, PROJECT_STATUS.md, ROADMAP.md, and the authoritative initial spec/PRD/plan synchronized. Use when starting or resuming a project session, initializing project documentation from a plan, finishing implementation, claiming a task is done, auditing stale project docs, or installing SessionStart and Stop lifecycle checks for Codex.
---

# Done Auditor

Use one project plan as product authority, load progress at session start, verify completion with evidence, and synchronize only the documents affected by the work.

## Resolve paths

Set `SKILL_DIR` to the directory containing this `SKILL.md`. Use:

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" <command>
```

Read [references/document-contracts.md](references/document-contracts.md) before initializing documents or deciding which document a change belongs in.

For a Chinese project, use `--locale zh-CN` with `new-plan`, `bootstrap`, or `install`. The locale is persisted in `.done-auditor/config.json`. A human-readable Chinese translation of this workflow is available in [SKILL.zh-CN.md](SKILL.zh-CN.md), with localized document contracts in [references/document-contracts.zh-CN.md](references/document-contracts.zh-CN.md).

## Choose the workflow

- New project without a plan: create and complete an initial plan, then install.
- Existing project with a plan: install the project integration; it preserves existing documents.
- Session start or resume: consume the injected project context, then read source sections needed for the task.
- Material work completed: run the Done Audit, synchronize affected documents, and mark the session synchronized.
- Status-only question: read the five project documents and report their evidence; do not mutate them unless asked or drift is confirmed.

## Initialize a new project

Do not invent the four derived documents before the initial spec/PRD/plan is credible enough to act as product authority.

1. Discover an existing plan automatically or accept the user's explicit path.
2. If no plan exists, create a starting template:

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" new-plan --root <project-root> --title "<project name>"
```

For Chinese templates:

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" new-plan --root <project-root> --title "<项目名称>" --locale zh-CN
```

3. Work with the user to replace plan placeholders with the actual problem, users, scope, requirements, acceptance criteria, constraints, milestones, and open questions.
4. Install Done Auditor and derive the remaining four documents:

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" install --root <project-root> --plan <plan-path>
```

Add `--locale zh-CN` to derive Chinese project documents and install Chinese repo guidance.

5. Read the generated documents and refine their content semantically from the plan. The script creates a safe baseline; it cannot infer architecture or decisions that the plan does not establish.
6. Tell the user to trust the project and review the project hooks with `/hooks`. Codex skips new or changed command hooks until the exact hook definition is trusted.

The installer:

- preserves existing project documents unless `bootstrap --force` is explicitly requested;
- adds or refreshes a bounded Done Auditor block in `AGENTS.md`;
- merges `SessionStart` and `Stop` entries into `.codex/hooks.json` without replacing unrelated hooks;
- copies the deterministic hook script into `.codex/hooks/`;
- records the authoritative plan in `.done-auditor/config.json`.

## Start or resume a session

The trusted `SessionStart` hook reads the configured plan and four project documents, captures a workspace fingerprint, and injects a bounded project snapshot. Treat that snapshot as orientation, not as a substitute for reading the exact sections relevant to the task.

Before material work:

1. Confirm the authoritative plan path from `.done-auditor/config.json`.
2. Read `PROJECT_STATUS.md` and `ROADMAP.md`.
3. Read relevant sections of `ARCHITECTURE.md`, `DECISIONS.md`, and the plan.
4. Reconcile contradictions using this authority order:
   - accepted user instruction in the current turn;
   - authoritative initial plan for product behavior and acceptance criteria;
   - accepted decisions for durable tradeoffs;
   - architecture for current system structure;
   - roadmap for sequencing;
   - project status for current execution state.
5. Flag unresolved contradictions before implementing behavior that depends on them.

If hooks are unavailable, run the context command manually by piping a minimal hook payload:

```bash
printf '%s' '{"session_id":"manual","cwd":"<project-root>"}' | \
  python3 "<project-root>/.codex/hooks/done_auditor_hook.py" hook-session-start
```

## Run the Done Audit

Run this workflow before a final response that claims material work is complete.

1. Restate the requested outcome and convert it into observable acceptance checks.
2. Inspect the full diff and working tree, including untracked files.
3. Run relevant tests, lint, type checks, builds, and focused behavioral checks.
4. Verify generated artifacts can be opened or executed when applicable.
5. Review for regressions, accidental scope changes, placeholders, debug code, secrets, and unresolved TODOs.
6. Classify every required check as passed, failed, not run, or not applicable.
7. Run the deterministic state audit:

```bash
python3 "<project-root>/.codex/hooks/done_auditor_hook.py" audit --root <project-root>
```

8. Use one verdict:
   - `VERIFIED`: every material acceptance check passed with evidence.
   - `PARTIAL`: useful work is complete but a named check, dependency, or scope item remains.
   - `BLOCKED`: the requested outcome is not safely deliverable without external input or a failing prerequisite.

Never downgrade a failed check to “not applicable.” Never claim `VERIFIED` from code inspection alone when executable verification exists.

## Synchronize project documents

Update documents after verification so they describe the resulting state, not the intended change.

| Change | Required document update |
|---|---|
| Any material work session | `PROJECT_STATUS.md` |
| Components, boundaries, data flow, integrations, deployment, cross-cutting constraints | `ARCHITECTURE.md` |
| Durable choice with alternatives or future consequences | append `DECISIONS.md` |
| Milestones, sequencing, priorities, dependencies, dates | `ROADMAP.md` |
| Product scope, requirements, user behavior, acceptance criteria | authoritative initial spec/PRD/plan |

Do not touch every document mechanically. Preserve history in `DECISIONS.md`, keep status factual, and do not rewrite product authority to rationalize an implementation drift.

After semantic edits, record the synchronized fingerprint:

```bash
python3 "<project-root>/.codex/hooks/done_auditor_hook.py" mark-synced \
  --updated PROJECT_STATUS.md,ARCHITECTURE.md \
  --summary "<completed outcome>" \
  --verification "<commands and checks run>"
```

List only documents actually updated. `PROJECT_STATUS.md` is mandatory after material workspace changes.

## Understand lifecycle enforcement

- `SessionStart` is read-oriented: it loads progress and records the initial workspace fingerprint.
- `Stop` runs at turn scope, not only when a whole chat closes. It stays silent when no material workspace change occurred.
- When files changed after session start and the synchronized fingerprint is absent or stale, `Stop` prevents an unsupported completion claim and asks Codex to finish the audit and document sync.
- Hook scripts do not parse transcript internals because the official transcript format is not a stable interface.
- Project-local hooks run only in trusted projects and require explicit hook review.

## Report the result

End a material-work turn with:

```text
Done Audit: VERIFIED | PARTIAL | BLOCKED
Evidence: <tests, builds, focused checks, or concrete inspection>
Documents synchronized: <files, or none with reason>
Remaining: <open failures, risks, or none>
```

Keep the evidence concrete. Do not repeat the full project documents in chat.
