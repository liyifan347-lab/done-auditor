# {{PROJECT_NAME}} - Decisions

Last synchronized: {{TODAY}}
Product authority: [{{PLAN_PATH}}]({{PLAN_PATH}})

## Decision index

| ID | Decision | Status | Date |
|---|---|---|---|
| ADR-0001 | Use the initial plan as product authority | Accepted | {{TODAY}} |

## ADR-0001: Use the initial plan as product authority

- Status: Accepted
- Date: {{TODAY}}

### Context

The project needs one stable source for scope, requirements, and acceptance criteria while architecture, status, and roadmap evolve.

### Decision

Treat `{{PLAN_PATH}}` as product authority. Keep architecture in `ARCHITECTURE.md`, durable choices here, current execution state in `PROJECT_STATUS.md`, and sequencing in `ROADMAP.md`.

### Consequences

- Scope changes must update the initial plan.
- Implementation changes do not rewrite the plan unless product behavior or acceptance criteria change.
- Superseded decisions remain in this log with an explicit replacement link.

## Decision template

Copy this section for a durable, consequential choice:

### ADR-NNNN: Decision title

- Status: Proposed | Accepted | Superseded
- Date: YYYY-MM-DD

#### Context

What forced a choice?

#### Decision

What was chosen?

#### Alternatives considered

What credible alternatives were rejected, and why?

#### Consequences

What becomes easier, harder, constrained, or newly required?

## Update policy

Append decisions that materially constrain future work. Do not log routine implementation details or rewrite historical rationale silently.
