# EJRIS | Scholarly Manuscript Revision Agent

**Local-First, Skill-Based, Evidence-Grounded Research Agent Framework**

EJRIS is an evolving research-agent framework whose first and primary application is a professional assistant for revising scholarly manuscripts and responding to editors and reviewers. It combines governed AI reasoning, deterministic document processing, scientific evidence, explicit researcher decisions and reproducible audit trails.

> **Architecture baseline: V1.0 — approved design, 2026-12-06.** The architecture below is the development target, not a claim that every component is implemented or validated.

[Architecture specification](docs/EJRIS_ARCHITECTURE_V1.md) · [Architecture-to-code mapping](docs/EJRIS_CODE_MAPPING.md) · [Existing implementation](docs/architecture.md) · [Manuscript revision skill](.agents/skills/manuscript-revision/SKILL.md) · [Development PR #1](https://github.com/javad-chaharlang/scholarly-manuscript-revision-agent/pull/1)

## Project status

| Track | Status at architecture baseline |
| --- | --- |
| Default branch (main) | v0.4.0 implementation |
| Stabilization candidate | v0.6.0, [public development snapshot](https://github.com/javad-chaharlang/scholarly-manuscript-revision-agent/tree/48a13442e4b618a3cd53045e965cb2a025c8ed19); Python and browser CI passed; remaining M0 gates open |
| Architecture V1.0 | Approved target for incremental development |
| Production/public MVP release | Not yet certified |

**Verified development snapshot — 2026-12-06:** [commit `48a1344`](https://github.com/javad-chaharlang/scholarly-manuscript-revision-agent/commit/48a13442e4b618a3cd53045e965cb2a025c8ed19) passed 246 tests on Python 3.11, 246 tests on Python 3.12 and 1 real Chromium browser regression. See the [CI run](https://github.com/javad-chaharlang/scholarly-manuscript-revision-agent/actions/runs/47643964909) and [execution status](docs/EJRIS_EXECUTION_STATUS.md). This is a public development checkpoint, not a certified MVP release; the candidate is not yet merged into main.

See [Actions](https://github.com/javad-chaharlang/scholarly-manuscript-revision-agent/actions) for actual test results. Package version and architecture version are independent. The existing application is retained; the framework is being extracted incrementally, not rewritten from scratch.

## What EJRIS is designed to do

- Analyze verbatim reviewer comments and identify scientific, methodological and editorial gaps.
- Plan evidence-grounded revisions and prepare exact manuscript changes and reviewer responses.
- Present each comment, linked changes, evidence and proposed response together for researcher review.
- Apply approved edits deterministically to versioned copies of manuscripts, with reviewer-specific highlighting.
- Audit references, results, figures, tables, equations, structure and cross-document consistency.
- Export marked and clean manuscripts, a revision registry, response letter and QA/audit records.
- Support independent skill use, a local research studio and an extensible framework for additional research capabilities.

## Architecture V1.0

```mermaid
flowchart TB
    U["Researcher / Developer"]
    subgraph Local["Local EJRIS application — modular monolith"]
        L1["L1 · Interaction — Studio / CLI / SDK"]
        L2["L2 · Application — Project / Workspace / Artifacts"]
        L3["L3 · Core orchestration — Workflow / Task / State / Approval"]
        L4["L4 · Skills and extensions — Manuscript Revision / Domain Packs / Plugins"]
        S["L5a · Semantic engine — Context / Model adapters / Structured outputs"]
        D["L5b · Deterministic engine — Document tools / Validators / QA"]
        L6["L6 · Evidence / Knowledge / Memory / Retrieval"]
        L7["L7 · Private workspace — Sources / Registry / Versions / Audit"]
        G["Governance — Policy / Human approval / Provenance / Recovery"]
        L1 --> L2 --> L3
        L3 --> L4
        L4 --> S
        L4 --> D
        L3 --> D
        S --> L6
        D --> L7
        L6 --> L7
        G -. controls .-> L3
        G -. controls .-> S
        G -. controls .-> D
    end
    U --> L1
    S --> T["L8 · Transmission policy gate"]
    T --> E["Optional external models / literature services"]
```

**Architecture principle:** AI proposes; the researcher authorizes; deterministic tools apply; QA verifies. No model may directly approve, verify or release a manuscript. The external-service boundary is not a storage layer; external access must pass an explicit policy gate.

| Layer | Responsibility |
| --- | --- |
| L1 Interaction | Existing Streamlit studio, CLI, developer SDK target |
| L2 Application | Project lifecycle, session, configuration, artifacts |
| L3 Core orchestration | Workflow, tasks, state, approvals, recovery, audit |
| L4 Skills and extensions | Primary manuscript skill, domain knowledge packs, trusted plugins |
| L5 Dual execution | Semantic reasoning isolated from deterministic file processing |
| L6 Knowledge and memory | Evidence, knowledge, approved memory and retrieval |
| L7 Local workspace | Confidential inputs, canonical records, versions and releases |
| L8 External boundary | Controlled optional model/literature services |

The full specification defines ten architecture principles, twelve logical agent roles, twelve workflow stages, seven human gates, ten QA categories, five memory scopes, data contracts, extension boundaries and MVP acceptance criteria.

## Manuscript Revision Skill — the primary application

```mermaid
flowchart TD
    A["1. Intake"] --> B["2. Comment inventory"]
    B --> C["3. Gap analysis"] --> D["4. Revision plan"]
    D --> E{"5. Plan approved?"}
    E -->|No| D
    E -->|Yes| F["6. Exact text and comment-package approval"]
    F --> G["7. Controlled revision"]
    G --> H["8. Reference lock"] --> I["9. Scientific integrity"]
    I --> J["10. Structural and visual QA"] --> K["11. Response finalization"]
    K --> L{"12. Consistency and final approval"}
    L -->|Pass| M["Local release package"]
    L -->|Issues| N["Reopen affected stage and invalidate stale approvals"]
    N --> D
```

Each exact reviewer comment has a stable identifier, such as `R1-C01`, with links to actions, evidence, approved drafts, applied changes, locations and its response. Shared changes are applied once and linked to every affected comment. Reviewer 1 uses yellow, Reviewer 2 bright green, and shared/general revisions violet. The target supports additional reviewers through a deterministic palette plus explicit identifiers; color alone is not sufficient.

### Expected deliverables

| Artifact | Purpose |
| --- | --- |
| Highlighted revised DOCX | Traceable changes and reviewer attribution |
| Clean revised DOCX | Equivalent approved scientific content without system highlights |
| Revision_Master.xlsx | Comment/action/evidence/approval/change registry |
| Response-to-reviewers letter | One traceable entry per exact comment |
| QA report and audit records | Scientific, structural, visual and consistency evidence |
| Local submission package | Approved artifacts and immutable release manifest |

Complex Word objects, including OMML equations and citation fields, remain manual or guarded until automated mutation and preservation are validated. EJRIS does not fabricate references, experiments, results or change locations.

## Local quick start

Python 3.11+ is declared by the package; compatibility is under regression validation. From the repository root:

```bash
python -m pip install -e .
python scripts/run_app.py
```

Open the local URL shown by the launcher and choose a confidential workspace **outside the repository**. The existing semantic integration uses the authenticated Codex CLI session, not a direct API key. Check local capability with `python scripts/check_codex_health.py`. The optional live test sends anonymous synthetic text only.

For development:

```bash
python -m pip install -e ".[dev]"
python -m pytest -ra
```

See the [user guide](docs/user-interface-guide.md), [agent integration](docs/agent-integration-workflow.md), [privacy policy](docs/privacy-and-transmission.md) and [pilot checklist](docs/real-project-pilot.md).

## Privacy and scientific integrity

Local-first does not mean every model runs offline. External semantic tasks require review and approval of the exact permitted context. Original documents, research data, private memory, credentials, project workspaces, model outputs and confidential audit records must never be committed. Only code, generic policies, documentation, templates and anonymous synthetic fixtures belong in this public repository.

## Development priorities

| Milestone | Scope |
| --- | --- |
| M0 — Stabilize | Recover v0.6, resolve regression failures, validate privacy and recovery |
| M1 — Complete the manuscript skill | Comment-centric workflow, evidence, Word preservation, QA, response and release |
| M2 — Extract reusable contracts | Core/skill boundaries, provider interface, local memory and one domain-pack example |
| M3 — Validate MVP | Synthetic end-to-end test, local pilot, extension test and installation documentation |
| Later | Advanced retrieval, multi-model review, broader plugins, additional skills and controlled scientific benchmark |

All code changes must be mapped to the architecture and accompanied by appropriate tests. An approved architecture is not a release approval. See the [mapping and acceptance gates](docs/EJRIS_CODE_MAPPING.md).

