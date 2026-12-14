---
name: design-review
description: An on-demand skill that implements the Autonomous Multi-Model Planning Protocol aligned with Ray Dalio's 5-Step Process and Antigravity Engineering Philosophy. Don't use for code diffs (use code-review or pr-agent-review) or spec.md reviews (use spec-review).
---
# Design-Review Protocol

The `design-review` skill evaluates an architectural design document within the 5-File Architecture (`design.md`) against its governing specification (`spec.md`), requirement traceability (`REQ-XXX`), and TDD rigor. It operationalizes Ray Dalio's 5-Step Process using the **Modular Review Architecture** (`docs/specs/2026-09-16-modular-review-flows/`).

## Antigravity & Dalio 5-Step Integration
- **Step 1: Set Clear Goals:** Ensure architectural design traces to goals established in `Antigravity Disambiguation (/grill-me)` and `spec.md`.
- **Step 2: Don't Tolerate Problems:** Rigorously eliminate design flaws; zero tolerance for deferred debt or unaddressed defects.
- **Step 3: Root Cause Diagnosis:** Isolate root causes grounded in repository evidence per `attention-guard/rules/AGENTS.md`.
- **Step 4: Deterministic Design:** Structure implementation plans via `Antigravity Planning Mode` (inline plan + tool-only `ask_question` `"(Recommended) Proceed"` when `exit_plan_mode` Plan Mode is active, or `implementation_plan.md` when `exit_plan_mode` is absent) with concise pointer briefs.
- **Step 5: Execution Accountability:** Pragmatic execution (direct Primary Agent or `invoke_subagent` / `run_workflow` / `swarm`) strictly gated by `attention-guard/rules/AGENTS.md`.

```mermaid
stateDiagram-v2
    [*] --> Audit
    Audit --> Governance : 1. Clean
    Audit --> Remediation : 2. Defects Found

    Remediation --> Audit : 3. Re-Audit Loop
    Remediation --> Governance : 4. Escalated

    Governance --> Done : 5. Approved ("Proceed")
    Governance --> Audit : 6. Guided Retry
    Governance --> [*] : 7. Rejected / Abort
    Done --> [*]
```

## Review Execution Lifecycle

### Audit (Read-Only)
1. **Discover Target:** Resolve design target:
   - Explicit argument: `$1` if provided.
   - Active package: `docs/specs/<feature-id>/design.md`.
   - Fallback: Newest file in `docs/specs/**/design.md` or `docs/plans/*.md`.
2. **Spec Precondition Check:** Ensure governing `spec.md` is present and approved. If missing, halt with escalation unless explicitly running with `--no-spec` for standalone plans.
3. **Execute Audit:** Run the isolated review engine via `<plugin-dir>/scripts/peer_review.py` (`~/.gemini/config/plugins/ai-review-plugin/scripts/peer_review.py`):
   ```bash
   python3 <plugin-dir>/scripts/peer_review.py --target <resolved_design> --mode design --repo <repo_root> --spec <resolved_spec> --output-file review.json [--prior-review <path>]
   ```
   *(Run `run_command` with `WaitMsBeforeAsync: 10000, NotificationTimeoutSeconds: 180` and end the turn if backgrounded—never poll with timers.)*
   - **Zero-History Epistemic Falsification:** `peer_review.py --mode design` runs in an isolated zero-history process to prevent carried Thought Signature confirmation bias, applying **Constructive Counterexample Search** (concrete input + interleaving breaking `INV-1..N` / `State × Event` transitions) and the **Subtraction Razor** (flagging unbacked mirrored state, dead abstractions, or multi-option ADRs missing an Inversion Bound).
4. **Evaluate Verdict:**
   - **`1. Clean`** (No P0/P1 issues): Transition directly to **Governance**.
   - **`2. Defects Found`** (P0 or P1 issues present): Transition to **Remediation**.
   - **P2-Only Guard:** Advisory findings (P2/P3) do NOT block progression to Governance.
   - **System Error:** Escalate failure immediately (`review_status`: `"approved"` or `"rejected"`).

### Remediation
1. **Issue Triage:** Review each P0/P1 issue. Distinguish accepted defects (`1a`) from disputed feedback (`1b`).
2. **Root Cause Diagnosis (Dalio Step 3):**
   - Isolate root causes against live code and governing specifications per `attention-guard/rules/AGENTS.md`.
   - If second failure or ambiguous, dispatch an external second-opinion engine (WorkBuddy or Codex).
3. **Stateless Rebuttal Protocol:**
   - For disputed findings, append evidence-backed technical rationale to the prior review context.
   - Do NOT run multi-turn debate loops; inject rebuttal directly into `--prior-review`.
4. **Escalation Ceiling:**
   - If `escalation_counter < 3`: Apply design amendment, mirror to `implementation_plan.md` (or inline chat plan when `exit_plan_mode` Plan Mode is active), and transition back to **Audit** (`3. Re-Audit Loop`) with `--prior-review`.
   - If `escalation_counter >= 3`: Stop autonomous loops and transition directly to **Governance** (`4. Escalated`).

### Governance
1. **Human Gate Presentation:** Present the review verdict and findings dashboard to the user.
2. **User Authorization Gate (`attention-guard/rules/AGENTS.md`):** Await explicit user action:
   - **`5. Approved` ("Proceed"):** Authorize proceeding to execution.
   - **`6. Guided Retry`:** User provides direction; reset `escalation_counter = 0`.
   - **`7. Rejected`:** User rejects design.
3. **Audit Ledger Persistence:**
   - Archive the review record to `docs/specs/<feature-id>/reviews/design-v<N>.json`.
   - Synchronize `docs/specs/INDEX.md` by keeping `Status` matched to `spec.md` (record approval in `spec.md` `## Approvals and lifecycle history`) and appending/updating `([review](./<feature-id>/reviews/design-v<N>.json))` after `[spec](./<feature-id>/spec.md)`.
