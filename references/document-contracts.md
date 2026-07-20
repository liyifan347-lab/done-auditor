# Done Auditor document contracts

## Contents

1. Authority model
2. Initial spec, PRD, or plan
3. ARCHITECTURE.md
4. DECISIONS.md
5. PROJECT_STATUS.md
6. ROADMAP.md
7. Synchronization rules
8. Codex lifecycle mapping

## Authority model

Use one configured initial spec, PRD, or plan as product authority. Derived documents answer different questions and must not compete with it.

| Document | Primary question | Time horizon |
|---|---|---|
| Initial spec/PRD/plan | What are we building, for whom, and how is success proven? | Product baseline |
| ARCHITECTURE.md | How is the current system structured to deliver it? | Current technical shape |
| DECISIONS.md | Why were consequential choices made? | Durable history |
| PROJECT_STATUS.md | What is true right now, with what evidence? | Present |
| ROADMAP.md | What outcome comes next and in what sequence? | Future execution |

When documents disagree, do not silently pick the most convenient statement. Resolve the contradiction or record it as a blocker.

## Initial spec, PRD, or plan

Required content:

- concrete problem and current workaround;
- primary users and desired outcome;
- in-scope and out-of-scope boundaries;
- requirements with stable identifiers when useful;
- observable acceptance criteria;
- constraints, assumptions, dependencies, and open questions;
- milestone-level delivery shape.

Update it only when product behavior, scope, requirements, or acceptance criteria change. Implementation progress belongs elsewhere.

Codex documents `AGENTS.md` as durable repo guidance and recommends execution-plan templates such as `PLANS.md` for longer-running work. OpenAI does not prescribe these four exact derived filenames; this skill defines their separation to prevent one catch-all status file from becoming contradictory.

Official context:

- Codex customization and skills: https://learn.chatgpt.com/docs/customization/overview
- Custom instructions with AGENTS.md: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- Codex execution plans: https://developers.openai.com/cookbook/articles/codex_exec_plans

## ARCHITECTURE.md

Record only the current or accepted target system structure:

- system boundary and external actors;
- components and responsibilities;
- interfaces, dependencies, data flow, and control flow;
- deployment and operational topology when material;
- cross-cutting security, privacy, reliability, and performance constraints;
- known architectural gaps.

Update after structural changes. Do not store session logs, backlog ordering, or abandoned alternatives here.

## DECISIONS.md

Use an append-oriented ADR log for choices that constrain future work. Each decision should contain:

- stable ID and title;
- status and date;
- context that forced the decision;
- chosen direction;
- credible alternatives considered;
- consequences and follow-up obligations;
- superseding decision when later replaced.

Do not add an ADR for routine edits with no durable tradeoff. Never erase an accepted historical decision to make the current implementation look inevitable.

## PROJECT_STATUS.md

Maintain the most operational document:

- current outcome and phase;
- completed work backed by evidence;
- work in progress;
- blockers, risks, and degraded checks;
- verification table;
- next actions;
- compact session log.

Update after every material work session. “Files changed” is not completion evidence. Distinguish passed, failed, not run, and not applicable checks.

## ROADMAP.md

Organize future work by outcomes, not a dump of tasks:

- target outcome;
- milestones with exit evidence;
- now, next, and later sequence;
- dependencies and risks;
- changed priorities or dates.

Update when sequencing or milestone scope changes. Put product scope changes in the plan and durable tradeoffs in decisions.

## Synchronization rules

1. Read before writing.
2. Update documents after verifying the resulting state.
3. Preserve user-authored structure when it already satisfies the contract.
4. Use precise dates and evidence.
5. Avoid duplicating the same narrative across all five documents.
6. Link documents instead of copying large sections.
7. Record unknowns explicitly rather than inventing architecture or progress.
8. Keep generated baseline placeholders visible until evidence replaces them.

## Codex lifecycle mapping

The current Codex manual assigns these responsibilities:

- `AGENTS.md`: automatically loaded durable repo guidance, including what “done” means and how to verify work.
- Skills: reusable workflows with instructions, scripts, references, and assets.
- `SessionStart` hooks: thread-start context injection for `startup`, `resume`, `clear`, and `compact` sources.
- `Stop` hooks: turn-scoped validation and continuation feedback.

Project hooks load only for trusted projects. Codex requires review and trust of the exact command-hook definition, and changed hooks require review again. Hook commands receive the session working directory and JSON input on stdin. Keep hook output bounded and free of secrets.

Official context:

- Codex hooks: https://learn.chatgpt.com/docs/hooks
- Codex configuration: https://learn.chatgpt.com/docs/config-file/config-basic
