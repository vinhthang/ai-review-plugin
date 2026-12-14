---
name: spec-review
description: An on-demand skill that performs a rigorous architectural peer review on design specifications in docs/specs/. Don't use for authoring new specs (use spec-driven) or reviewing code diffs (use code-review).
---
# Spec-Review Protocol

The `spec-review` skill conducts an adversarial architectural peer review of a design specification document before any implementation plan is drafted. It operationalizes Ray Dalio's 5-Step Process using the **Modular Review Architecture** (`docs/specs/2026-09-16-modular-review-flows/`).

## Antigravity & Dalio 5-Step Integration
- **Step 1: Set Clear Goals:** Verify specification requirements against user intent established in `Antigravity Disambiguation (/grill-me)`.
- **Step 2: Don't Tolerate Problems:** Rigorously identify structural flaws. Zero tolerance for deferred defect backlogs; resolve all issues directly.
- **Step 3: Root Cause Diagnosis:** Isolate root causes grounded in repository evidence per `attention-guard/rules/AGENTS.md`.
- **Step 4: Deterministic Design:** Formalize verifiable specifications ready for planning in `Antigravity Planning Mode` (inline plan + tool-only `ask_question` `"(Recommended) Proceed"` when `exit_plan_mode` Plan Mode is active, or `implementation_plan.md` when `exit_plan_mode` is absent).
- **Step 5: Execution Accountability:** Human authorization gate governed by `attention-guard/rules/AGENTS.md`.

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
1. **Discover Target:** Resolve target `spec.md` using the resolution hierarchy:
   - Explicit argument: `$1` if provided.
   - Active package: `docs/specs/<feature-id>/spec.md`.
   - Fallback: Scan recursively across `docs/specs/**/spec.md` and `docs/specs/*.md` (excluding `INDEX.md`) sorted by `mtime` descending.
2. **Execute Audit:** Run the isolated review engine via `<plugin-dir>/scripts/peer_review.py` (`~/.gemini/config/plugins/ai-review-plugin/scripts/peer_review.py`):
   ```bash
   python3 <plugin-dir>/scripts/peer_review.py --target <resolved_spec> --mode spec --repo <repo_root> --output-file review.json [--prior-review <path>]
   ```
   *(Run `run_command` with `WaitMsBeforeAsync: 10000, NotificationTimeoutSeconds: 180` and end the turn if backgrounded—never poll with timers.)*
3. **Evaluate Verdict:**
   - **`1. Clean`** (No P0/P1 issues): Transition directly to **Governance**.
   - **`2. Defects Found`** (P0 or P1 issues present): Transition to **Remediation**.
   - **P2-Only Guard:** Advisory findings (P2/P3) do NOT block progression to Governance.
   - **System Error:** Escalate failure immediately (`review_status`: `"approved"` or `"rejected"`).

### Remediation
1. **Issue Triage:** Review each P0/P1 issue. Distinguish accepted defects (`1a`) from disputed feedback (`1b`).
2. **Root Cause Diagnosis (Dalio Step 3):**
   - Isolate root causes against live code and specification invariants per `attention-guard/rules/AGENTS.md`.
   - If second failure or ambiguous, dispatch an external second-opinion engine (WorkBuddy or Codex).
3. **Stateless Rebuttal Protocol:**
   - For disputed findings, append evidence-backed technical rationale to the prior review context.
   - Do NOT run multi-turn debate loops; inject rebuttal directly into `--prior-review`.
4. **Escalation Ceiling:**
   - If `escalation_counter < 3`: Apply document amendment and transition back to **Audit** (`3. Re-Audit Loop`) with `--prior-review`.
   - If `escalation_counter >= 3`: Stop autonomous loops and transition directly to **Governance** (`4. Escalated`).

### Governance
1. **Human Gate Presentation:** Present the review verdict and findings dashboard to the user.
2. **User Authorization Gate (`attention-guard/rules/AGENTS.md`):** Await explicit user action:
   - **`5. Approved` ("Proceed"):** Authorize proceeding to planning (inline chat plan + `exit_plan_mode(plan=...)` when `exit_plan_mode` is active, or `implementation_plan.md` when absent).
   - **`6. Guided Retry`:** User provides direction; reset `escalation_counter = 0`.
   - **`7. Rejected`:** User rejects specification.
3. **Audit Ledger Persistence:**
   - Archive the review record to `docs/specs/<feature-id>/reviews/spec-v<N>.json`.
   - Synchronize `docs/specs/INDEX.md` by keeping `Status` matched to `spec.md` (record approval in `spec.md` `## Approvals and lifecycle history`) and appending/updating `([review](./<feature-id>/reviews/spec-v<N>.json))` after `[spec](./<feature-id>/spec.md)`.
