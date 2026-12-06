# EJRIS Architecture V1.0

**Status:** Approved architecture baseline for development, 2026-12-06.  
**Scope:** Local-first research-agent framework; manuscript revision is the first and primary application.  
**Baseline implementation:** main v0.4.0; preserved v0.6.0 candidate from commit `9a80a21e4d4a2245e9cdc4118e515dd87f1fb00f`, under [stabilization PR #1](https://github.com/javad-chaharlang/scholarly-manuscript-revision-agent/pull/1).  
**Normative intent:** target design, not certification of implemented capabilities. Existing behavior and mandatory safety gates remain in force until a tested migration changes them.

## 1. Product and architectural decisions

EJRIS supports three modes: standalone manuscript-revision Agent Skill, local Studio, and developer framework. The primary product is a complete professional manuscript revision and reviewer response assistant. Generalization must not delay or regress that product.

Use a Python modular monolith, retaining Streamlit and the existing CLI. Logical layers are not independently deployed microservices. Preserve the existing `scholarly_revision` package and workspace compatibility. Introduce generic interfaces only where reuse is demonstrated. Do not duplicate the runtime, move files speculatively, or let the UI own workflow truth.

| ID | Principle | Required behavior |
| --- | --- | --- |
| P01 | Local-first | Confidential data stays in user-controlled storage outside Git. |
| P02 | Skill-based | Domain knowledge and workflow policy are separated from generic execution. |
| P03 | Evidence-grounded | Scientific assertions and changes are linked to verified sources or explicit author decisions. |
| P04 | Human-in-the-loop | Mandatory scientific and release decisions remain with the researcher. |
| P05 | Traceability | Exact comments, actions, evidence, drafts, changes and responses are linked. |
| P06 | Deterministic execution | Authorized file operations are reproducible and verifiable. |
| P07 | Model independence | Providers use a common interface; Codex is the initial adapter. |
| P08 | Extensibility | New skills and domain packs do not require a core rewrite. |
| P09 | Recoverability | Persist checkpoints, versions and run state; support safe retry and restart. |
| P10 | Scientific integrity | Never fabricate citations, results, experiments, locations or verified status. |

## 2. Logical architecture

```mermaid
flowchart TB
    R["Researcher / Developer"]
    subgraph Local["Local modular monolith"]
      L1["L1 Interaction"]
      L2["L2 Application facade"]
      L3["L3 Core orchestration and state"]
      L4["L4 Skills / Domain Packs / Plugins"]
      S["L5a Semantic engine"]
      D["L5b Deterministic engine"]
      K["L6 Evidence / Knowledge / Memory / Retrieval"]
      W["L7 Confidential workspace"]
      P["Cross-cutting policy / Approvals / Audit / Recovery"]
      L1 --> L2 --> L3
      L3 --> L4
      L4 --> S
      L4 --> D
      L3 --> D
      S --> K
      K --> W
      D --> W
      P -. controls .-> L3
      P -. controls .-> S
      P -. controls .-> D
    end
    R --> L1
    S --> G["L8 Approved transmission boundary"]
    G --> X["Optional external services"]
```

| Layer | Components and responsibilities |
| --- | --- |
| L1 Interaction | Studio, CLI, SDK; dashboard, project portfolio, comment-centric revision workspace, approval center, agent monitor, document/evidence views, QA, memory, skills and settings. |
| L2 Application | Application facade, project/workspace/session/configuration/artifact managers, event delivery. Existing unified orchestrator is the starting point. |
| L3 Core | Workflow engine, state machine, task/run manager, registries, policy and approval enforcement, audit and recovery. No manuscript-specific decision logic in the eventual reusable core. |
| L4 Skills | Skill manifests, workflow definitions, prompts, schemas, policies, validators, domain packs and trusted plugins. |
| L5 Execution | Semantic lane: context, model adapter, structured-output validation and author review. Deterministic lane: authorized file operations and independent checks. |
| L6 Knowledge | Project evidence, general/domain knowledge, approved memory and retrieval. Memory never substitutes for evidence. |
| L7 Storage | Private sources, structured registry, working files, versions, checkpoints, audit and immutable releases. |
| L8 External boundary | Explicit authorization and minimal context for external inference and literature services; no direct access from public source control. |

Dependency direction: UI/CLI call the application facade; application composes core and skill implementations. Core defines ports and must not import Streamlit, manuscript-specific models or provider SDKs. Skills implement contracts and use authorized core services. Provider/storage/tool adapters implement ports. Composition roots wire concrete dependencies. The legacy package remains the implementation adapter until migration tests pass.

## 3. Extension model

- **Skill:** complete research capability with workflow, policy, schemas, prompts, tools and validators. Manuscript Revision is the first production target.
- **Domain pack:** specialized knowledge, terminology, evidence rules and validation extensions for a shared skill; examples include general science, AI and quantum computing.
- **Plugin:** executable adapter/tool/provider or new skill integration. Initially install only explicitly trusted local code. A manifest is a declaration, not a sandbox; untrusted plugins require separate process isolation, restricted filesystem and network access before support.
- **Agent role:** task policy plus prompt/context/output contract, not necessarily a separate model, process or autonomous agent.

Keep the portable `.agents/skills/manuscript-revision/SKILL.md` and its references. Bind it to runtime capabilities via a manifest. Avoid duplicating scientific policy text.

Illustrative manifest (target schema, not implemented contract):

```yaml
id: manuscript_revision
version: "1.0.0"
core_api: "1"
entry_workflow: manuscript_revision
capabilities:
  - reviewer_analysis
  - revision_planning
  - manuscript_revision
  - scientific_qa
  - response_generation
permissions:
  workspace_read: true
  approved_artifact_write: true
  external_network: approval_required
governance:
  human_approval: required
  evidence_grounding: required
  traceability: required
```

Target interfaces: SkillManifest, SkillRegistry, WorkflowDefinition, TaskDefinition, TaskRun, ContextManifest, ModelProvider, ToolContract, EvidenceRecord, ApprovalRecord, ArtifactRecord and StoragePort. Validate versions, stable IDs, schemas and capability declarations at registration. A tool call must have a scoped input/output contract and permission decision; log actual execution, not just model intent. Extension acceptance requires a small independent example registered without modifying core control logic.

## 4. Core execution and governance

The persisted state machine is authoritative for allowed transitions; the model cannot directly approve, mutate source documents, verify scientific findings or release artifacts. All state-changing commands pass through application/core services. Each task records project ID, task ID, linked records, input hashes, schema, policy and provider version, run ID, outcome and timestamps.

Semantic execution: define task -> construct minimal context -> review exact payload and authorize transmission if external -> run provider -> preserve raw result privately -> validate schema and evidence IDs -> author review/import where required -> advance allowed workflow. Failed validation blocks import or returns a bounded retry. Prompt injection in manuscripts and retrieved text is treated as untrusted data, not authority. No arbitrary tool action based on text alone.

Deterministic execution: resolve approved target -> validate scope, source, versions and hashes -> create staged copy -> apply allowed operation -> verify result -> record change and artifact hashes -> commit the checkpoint. Failure must not publish incomplete outputs as verified. Retries must avoid duplicate mutations; stale decisions require reapproval. Concurrency starts at one active semantic task per project and conservative global limits. Cancellation, crash recovery, idempotency and audit reconciliation are required.

Provider strategy: Codex CLI and MockProvider first. Common ModelProvider contract supports capability detection, structured response, timeout, cancellation, run metadata and errors. Optional OpenAI API, Anthropic API, Ollama/local and custom adapters follow verified need. The same model may serve multiple roles. External and local providers remain subject to task policy and context restrictions.

Operating modes: offline (deterministic and validated local models), controlled online (approved remote tasks), and hybrid. Preserve Pilot Mode and manual author controls until tested. Automation can execute permitted steps, but cannot bypass mandatory approvals. Semi-autonomous mode is the target default after pilot validation.

## 5. Manuscript Revision Skill

Twelve logical roles:

| ID | Role | Responsibility |
| --- | --- | --- |
| A01 | Intake | Validate source identity, readable inputs and project constraints. |
| A02 | Reviewer analysis | Preserve exact comments and interpret requests. |
| A03 | Gap analysis | Map concerns to evidence, sections and gaps. |
| A04 | Revision planning | Define actions, dependencies and verification methods. |
| A05 | Literature and citation | Verify reference identity, claim support and citation needs. |
| A06 | Methodology | Review method, assumptions and reproducibility. |
| A07 | Experimental integrity | Reconcile numbers, methods and conclusions with evidence. |
| A08 | Scientific writing | Produce grounded exact revision drafts. |
| A09 | Response writing | Prepare and reconcile per-comment responses. |
| A10 | Document processing | Coordinate approved deterministic operations. |
| A11 | Independent QA | Inspect scientific and document integrity; report blockers. |
| A12 | Release coordination | Check package readiness and final authorization. |

These are roles, not twelve mandatory LLM calls. Independent QA must have separate review context or checks; it does not automatically imply a second model.

### Twelve-stage workflow

| Stage | Required output / exit condition |
| --- | --- |
| W01 Intake | Verified authoritative inputs, source hashes and private workspace. |
| W02 Reviewer inventory | Verbatim comments, source order, stable IDs and exact coverage confirmed. |
| W03 Gap analysis | Interpretation, target, evidence needs and explicit ambiguity/blockers. |
| W04 Revision planning | Action, rationale, evidence, dependencies, target, highlight, response strategy and verification. |
| W05 Human plan approval | Scoped explicit decision; sensitive scientific decisions routed to author. |
| W06 Exact drafting and package approval | Exact old/new text or typed operations, proposed response and per-comment decisions bound to hashes. |
| W07 Controlled revision | Approved edits only; versioned source-preserving copies and verified change log. |
| W08 Reference lock | Verified bibliographic records, citation placement, claim support and journal style. |
| W09 Scientific integrity | Evidence-based result, method, unit, statistical and claim checks; no invented experiments. |
| W10 Structural and visual QA | Document objects, references, layout and page-level inspection. |
| W11 Response finalization | Approved response wording plus verified locations and actual change links. |
| W12 Consistency and release | Cross-document reconciliation, final visual checks of all Word outputs, named final approval and release manifest. |

Stages are recoverable, not an irreversible linear pipeline. New evidence or an altered source/decision invalidates dependent approvals, drafts, QA and release readiness. Reopen only affected stages; preserve history.

### Comment-centric data model

One immutable source comment identity per reviewer/editor/general comment; preserve exact wording, order, reviewer and source location. Stable IDs such as R1-C01, ED-C01 and GEN-C01 are independent of color.

```mermaid
erDiagram
    COMMENT }o--o{ ACTION : requests
    ACTION ||--o{ DRAFT : proposes
    DRAFT }o--o{ EVIDENCE : supported_by
    COMMENT ||--o{ APPROVAL : receives
    DRAFT ||--o{ CHANGE : applies
    CHANGE }o--o{ COMMENT : addresses
    COMMENT ||--o{ RESPONSE_VERSION : answered_by
    CHANGE }o--o{ RESPONSE_VERSION : substantiates
    CHANGE }o--|| ARTIFACT_VERSION : recorded_in
```

Record comment ID, exact text/hash, interpretation, status, action IDs, evidence IDs, target element IDs, exact draft, operation, author decision, applied change, verified location, highlight category and response version. A shared draft is authorized by all linked comments and applied only once. Approval is bound to the exact source, comment, complete draft and relevant evidence scope. New comments, removed comments, duplicate IDs and stale hashes must block affected mutation/reuse. A response must never claim a change that was not applied and verified.

Allow approve, approve with edits, request rewrite, need evidence, defer, and justified rejection/partial acceptance. Unresolved evidence or ambiguity stops the affected item; release stops on unresolved mandatory blockers. Target addition: support a fully approved no-change response path when all requests are legitimately addressed without editing, instead of requiring a dummy edit. This is a migration requirement, not existing behavior.

### Human gates

| Gate | Decision |
| --- | --- |
| G0 | Verify authoritative inputs and extracted inventory. |
| G1 | Approve revision plan. |
| G2 | Approve exact proposed manuscript text or operation. |
| G3 | Approve each comment package, response and linked drafts. |
| G4 | Approve novelty, experimental conclusions, statistical interpretation, rejection/partial acceptance whenever implicated (not merely at a later numbered stage). |
| G5 | Approve page-level visual QA of final Word deliverables. |
| G6 | Approve final immutable release package. |

Transmission and validated-output import gates are separate and remain enforced. Decisions record actor, time, scope, hashes and rationale where appropriate. G2 and G3 must precede mutation; G4 applies before any affected action. Manual, assisted, semi-autonomous and governed-autonomous modes differ only in execution autonomy, not mandatory decision requirements.

## 6. Knowledge, evidence and memory

Evidence Store = project-authorized source material and provenance; Knowledge Base = generic domain and journal rules; Research Memory = approved preferences and experience; Retrieval Engine = scoped search. Evidence records identify source, version/hash, location, verification state and claim links. Retrieved text is not automatically verified.

| Memory | Scope |
| --- | --- |
| Session | Current interaction; not authority for persisted approvals. |
| Project | Project-local decisions and state; canonical records remain authoritative. |
| User | Approved personal preferences. |
| Experience | Explicitly approved reusable and sanitized patterns. |
| Domain | Versioned domain rules and knowledge. |

Default project isolation. Cross-project transfer is opt-in and reviewable. Provide inspect, edit, delete and export for memory; deletion also handles derived indexes. Never publish private memory or automatically learn from confidential files across projects. MVP uses local text/metadata retrieval; vector search and advanced RAG require demonstrated value and privacy tests.

## 7. Storage, documents and artifacts

Workspace outside the Git checkout; logical layout (preserve existing paths during migration):

```text
EJRIS_Workspace/
  user_settings/  knowledge/  memory/  project_registry/
  projects/PROJECT-ID/
    inputs/  config/  working/  registry/
    agent_runs/  versions/  backups/  qa/  audit/
    outputs/  releases/
```

One canonical structured revision registry is the target source of truth. Current JSON/workbook behavior must be audited and migrated explicitly: keep validated structured records behind a storage interface, generate Excel as a review/export projection, and import human Excel edits only via validated commands. Never silently choose between conflicting records. Preserve existing workspace compatibility, schema versions and recovery. SQLite is optional when transaction/concurrency requirements justify it. Source files and generated artifacts are versioned and hashed; no source overwrite.

Document tools: DOCX structural read/write, OMML equation preservation and eventually typed mutation, figure and table tools, citation fields, cross-references, highlighting, version manager, Excel registry, response letter, rendering and package export. Unsupported complex Word objects remain manual-only until tested, with explicit change/evidence records. PDF inputs and rendering are supported only to the extent verified by concrete adapters. Do not infer native equation edit support from a text audit.

Reviewer 1 yellow, Reviewer 2 bright green, shared/general violet. Reviewer 3+ deterministic Word-compatible palette, with stable IDs for any reused color. Record the comment IDs and actual change locations independently of the visible highlight. Preserve original user formatting and highlights when creating the clean copy; remove system-created marks only.

Required output classes: marked DOCX, clean DOCX with equivalent approved scientific content, Revision_Master.xlsx, response letter, QA report and machine-readable audit records, plus a local final package/manifest. Existing filenames are retained until compatibility is verified. PDF report/ZIP naming are targets rather than claims of current support. Inspect every page of every Word deliverable before release; verified locations must correspond to the final document version.

## 8. QA and release

| ID | Category | Acceptance focus |
| --- | --- | --- |
| QA-01 | Scientific | Claims, novelty, limitations and evidence. |
| QA-02 | Methodological | Assumptions, algorithms and reproducibility. |
| QA-03 | Experimental | Values, units, statistics and results. |
| QA-04 | Citation | Reference identity, relevance, placement and consistency. |
| QA-05 | Mathematical | Equations, symbols, definitions and numbering. |
| QA-06 | Structural | Headings, tables, figures, captions, fields and cross-references. |
| QA-07 | Editorial | Scientific language, coherence and journal instructions. |
| QA-08 | Visual | Rendered page inspection and readability. |
| QA-09 | Traceability | Comment-action-evidence-change-response consistency. |
| QA-10 | Privacy and release | Scope, confidentiality, decisions and release hashes. |

Target severity: Critical, Major, Minor, Suggestion. Map to existing severity enums rather than silently changing them. Critical/Major findings block release until resolved and verified. Minor findings require disposition. Scientific and visual judgment is not replaced by schema or string matching. A QA finding identifies evidence, affected objects, remedy, severity, status and verification.

## 9. UI and package organization

Retain existing Streamlit shell with English/Persian support and state-aware navigation. Target six workspaces: Overview, Projects, Revision, QA, Knowledge, Settings. Main revision view presents exact comment, original text, proposed edits, evidence, response, color and decision together. Agent monitor shows actual task/run status; cost and duration only where measured. Keep full CLI and standalone Skill usage.

Target package organization (incremental, not a directive to move every module):

```text
src/
  ejris/
    core/          # orchestration, state, tasks, approvals, contracts
    application/   # facade and composition
    providers/     # provider adapters
    tools/ storage/ memory/ knowledge/ security/ audit/
    sdk/ ui/
  scholarly_revision/  # existing primary skill and compatibility implementation
.agents/skills/manuscript-revision/
domain_packs/
plugins/examples/
schemas/ templates/ config/ scripts/ tests/ evals/ docs/
```

Core must not depend on manuscript-specific code; adapter/registration is wired at application composition. The legacy import path, CLI entry points and local projects remain supported until regression and migration evidence justify a versioned change.

## 10. Privacy and security

Public repository: code, policies, templates, docs and anonymous synthetic fixtures only. Private workspace: manuscripts, reviewer correspondence, evidence, author details, raw model output, prompts containing private data, versions, backups, audit, releases and personal memory. Credentials stay in approved local credential facilities, never in logs or Git. A .gitignore is defense in depth, not a confidentiality guarantee.

External transmission uses minimum exact context, explicit review/consent, and payload hash; no unapproved network access. Local model privacy depends on actual configuration. Restrict paths to intended workspaces; validate archives, symlinks, role and hashes; avoid unsafe deletion and partial writes. Guard against prompt injection, stale approvals and invalid state transitions. Treat trusted plugins as code with local privileges; isolate untrusted ones before enabling them. No automatic journal submission.

## 11. Validation and MVP scope

Required testing: unit, integration, end-to-end, regression, security/privacy, performance (measured time/memory/cost where available) and scientific evaluation. Test negative paths, source preservation, shared edits, all comment coverage, no-change path, restart/retry, role/version contracts, exact payload authorization, malformed provider outputs, document preservation, visual QA and immutable release. CI uses synthetic fixtures and mocked inference only. Real-project pilots are private and separate.

MVP: complete manuscript workflow, deterministic Word/Excel outputs for supported operations, guarded manual fallback for unsupported complex objects, governed approvals, QA/release, local Studio/CLI, state/recovery, minimal core/skill and provider contracts, initial local memory and one domain-pack example. No mandatory external service beyond user-selected inference. Advanced RAG, multi-model ensembles, broad plugin ecosystem, additional research skills and formal benchmark publication are later scope.

Scientific evaluation design: compare direct LLM, workflow-only agent, governed workflow with QA, and full EJRIS with memory. Hold model, inputs and budgets comparable; use project-level splits, predefined measures and independent assessment. Track exact comment coverage, unsupported claims, verified traceability, human correction effort, document fidelity, cost and extension effort. No performance or novelty claim before evidence.

## 12. Change control

This document is the approved architecture baseline, independent of software release numbering. A change to this design requires a recorded rationale, affected architecture IDs and acceptance evidence. Prior repository instructions and mandatory workflow controls remain enforced until an explicitly documented, tested migration. Do not weaken existing approval gates to meet an MVP date.

Development sequence and source mapping: [EJRIS_CODE_MAPPING.md](EJRIS_CODE_MAPPING.md). Existing implementation snapshot: [architecture.md](architecture.md). Portable rules: [SKILL.md](../.agents/skills/manuscript-revision/SKILL.md) and [workflow.md](../.agents/skills/manuscript-revision/references/workflow.md).
