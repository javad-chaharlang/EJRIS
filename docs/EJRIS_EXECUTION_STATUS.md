# EJRIS execution status

Architecture authority: [EJRIS_ARCHITECTURE_V1.md](EJRIS_ARCHITECTURE_V1.md). Implementation map: [EJRIS_CODE_MAPPING.md](EJRIS_CODE_MAPPING.md). Development branch: ejris/stabilization-v0.6; [draft PR #1](https://github.com/javad-chaharlang/EJRIS/pull/1).

## M0 — baseline stabilization (open)

Evidence recorded 2026-12-06. Results below belong to exact revisions, not all subsequent commits.

| Commit | Change | Recorded CI evidence |
| --- | --- | --- |
| df1ae99 | Architecture synchronization | Both Python versions: 229/231 passed; two UI rerun failures. [Run](https://github.com/javad-chaharlang/EJRIS/actions/runs/47642716883) |
| 7426062 | Scope uploads, validate paths and archive limits, add actual browser regression | Both Python versions: 241/241 passed; browser failed workspace selection. [Run](https://github.com/javad-chaharlang/EJRIS/actions/runs/47643433189) |
| a226b12 | Preserve replaced projects; registry and exact document mutation guards | Both Python versions: 246/246 passed; browser still failed. [Run](https://github.com/javad-chaharlang/EJRIS/actions/runs/47643633534) |
| 4dbec76 | Resolve navigation before shared widgets, persist project selection | Browser: 1 passed (workspace/language/new browser session); Python regression failed on a nonserializable local formatter. [Run](https://github.com/javad-chaharlang/EJRIS/actions/runs/47643764246) |
| 48a1344 | Replace local formatter with top-level serializable function and primitive label map | Python 3.11: 246 passed; Python 3.12: 246 passed; real Chromium: 1 passed. [Run](https://github.com/javad-chaharlang/EJRIS/actions/runs/47643964909) |

The three CI jobs passed on the same head `48a13442e4b618a3cd53045e965cb2a025c8ed19`. The public development snapshot is available at [this immutable source tree](https://github.com/javad-chaharlang/EJRIS/tree/48a13442e4b618a3cd53045e965cb2a025c8ed19). M0 remains open: confidentiality/history audit and full recovery/acceptance evidence are not yet complete. The changed-file inventory contains source, tests, schemas and documentation; no new binary research artifacts were identified. This is not a content/history confidentiality certification. Do not merge while the evidence is incomplete. No production or final MVP release is claimed.

## Remaining architecture gates

- M1: W01–W12 complete with supported deterministic operations, evidence and approvals, guarded manual fallback for complex objects, full synthetic end-to-end output validation.
- M2: working minimal reusable core/skill/provider/storage contracts, initial local memory, one independent domain-pack example; no empty skeletons.
- M3: validated installation, recovery, private pilot and human visual/final QA; publish limitations and release only after required approvals.

For each iteration: inspect exact head and CI, identify a concrete defect, implement a small tested change, verify the next CI, record evidence, then advance. Never claim completion from source inventory alone. Public code and anonymous synthetic fixtures only. Do not expose private inputs or weaken approval gates. No live model calls in CI.

## UI iterations (L1/L2, G2/G3)

- `3b0f54f`: dashboard hierarchy, localized privacy, compact project context and visual artifact capture. [CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/47645197766): 246 passed on each Python version, 1 real browser test passed. [Synthetic screenshots](https://github.com/javad-chaharlang/EJRIS/actions/runs/47645197766/artifacts/15986056347) uploaded; visual inspection not yet certified.
- `7e7835b`: comment-centric review workspace and stale snapshot validation. [CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/47646474778): 251 passed on each Python version, 1 real Chromium test passed. Visual inspection, complete approval interaction tests and remaining M0/M1 gates are open.

## Repository identity

The existing repository was renamed to [EJRIS](https://github.com/javad-chaharlang/EJRIS), retaining the same repository ID, branches, history and PR #1. Project identity: Extensible Research Intelligence System. Python distribution and import names remain unchanged for compatibility. The rename is not a software release.

## M0 recovery and confidentiality increment

- `65a73c5`: repository rename synchronization. [CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/47657458056): 251 passed on each Python version; 1 browser test passed.
- Next increment: revalidate recovered drafts at restore time, replace stale form state, return to required uploads if missing, prevalidate cleanup identities; add offline public-history hygiene job. The audit checks reachable refs, restricted paths, pinned fixture identities and selected credential signatures without printing matched content. This is not exhaustive secret detection or manual fixture content certification. [CI at ee67596](https://github.com/javad-chaharlang/EJRIS/actions/runs/47678831983): 257 passed on each Python version, 1 Chromium test passed; public-history hygiene passed (34 commits, 509 unique path/object pairs, zero findings in implemented rules). UTF-16 BOM text support corrected the initial false positive. Manual fixture-content and visual checks remain open.

## W07 document integrity increment

Clean-copy generation preserves original OPC members and validates exact permitted marking changes, restores recorded author highlight colors, refuses overwriting existing copies, and blocks QA for unauthorized package differences. Version UI exposes recorded package verification separately from text checks. [CI at b30858c](https://github.com/javad-chaharlang/EJRIS/actions/runs/47700612804): 260 passed on both Python versions, 1 Chromium test passed, public-history hygiene 35 commits / 516 path-object pairs / zero findings. Compatibility of legacy independently resaved copies and visual rendering require review.

## W05–W10 governed drafting and QA increment

Lock prepared action identity, target, operation, highlight and manual-handling policy at draft import; reject imported approval/application state. Refuse mixed-format paragraph replacement, publish staged/reopened DOCX without overwrite, and expose recorded QA findings and current manuscript hash status in the UI. Added synthetic negative/positive regressions. [CI at 865f5d0](https://github.com/javad-chaharlang/EJRIS/actions/runs/47701047157): 268 passed in both Python versions, 1 Chromium test passed, 36 commits / 523 path-object pairs / zero history findings. The manual path for complex objects and actual QA interaction/visual acceptance remain open.

## W05–W07/L6 linked support increment

Resolve draft evidence/reference IDs from project-local registries, reject unknown/duplicate/unrelated IDs, expose linked status in comment review, and bind approved support metadata hashes to G3 before mutation and response preparation. Registry verification flags are recorded author assertions, not independent source-file, bibliographic or scientific verification. Legacy packages with linked support require renewed approval; no-link legacy packets remain compatible for application. Full claim-level evidence and source-file integrity validation are still required. [CI at f3c1b98](https://github.com/javad-chaharlang/EJRIS/actions/runs/47771104213): 271 passed on each Python version, 1 Chromium test passed, 37 commits / 532 path-object pairs / zero history findings.

## W11–W12 response and output integrity increment

Bind response import and verification to current manuscript and project-source hashes; reject stale inputs, changed approved wording, omitted verified changes and unrelated actions. Require current response report hashes for download and release. Verify downloadable manuscript aliases against immutable versions. Older response packages lacking the expanded snapshot require regeneration and review. [CI at 75fdc28](https://github.com/javad-chaharlang/EJRIS/actions/runs/47771935891): 274 passed on each Python version; browser and history scan passed. Full end-to-end governed release and human visual review remain open.

## Modern Studio and product showcase

[CI at ffa61b4](https://github.com/javad-chaharlang/EJRIS/actions/runs/47786011218): 275 passed on each Python version, one Chromium test passed, 43 commits / 553 path-object pairs / zero history findings. The approved public design image is not yet present in main; this does not block software development. Next increment: modern five-stage wizard, scoped validation and actual synthetic browser upload test; [CI at 7b84240](https://github.com/javad-chaharlang/EJRIS/actions/runs/47790659537): 276 passed on both Python versions, two Chromium tests passed, 44 commits / 560 path-object pairs / zero findings.

## Revision Studio increment

Actual comment-package metrics, wrapped response preview and explicit linked-draft selection; synthetic browser test for the approval workspace. [CI at df5fb18](https://github.com/javad-chaharlang/EJRIS/actions/runs/47819361545): 277 passed on each Python version, three Chromium tests passed, 45 commits / 566 path-object pairs / zero findings. Complete interaction coverage, RTL and visual acceptance remain open.

## Public showcase and L6 source integrity

The exact approved concept image is now present in main and development, pinned by its Git object identity. [CI at 4dd6a9d](https://github.com/javad-chaharlang/EJRIS/actions/runs/47821314930): 277 tests passed on each Python version, three Chromium tests passed, 47 commits / 568 path-object pairs / zero findings. Next increment binds declared local evidence source bytes to approval snapshots, exposes a read-only support inventory and suppresses stale QA dashboard metrics. Legacy metadata-only support does not certify a source file. Full claim-level evidence, registry consistency across response workflows, localization and visual acceptance remain open. New CI pending.

### Evidence path classification correction

[CI at 714c137](https://github.com/javad-chaharlang/EJRIS/actions/runs/47822034384): 279 passed and one failed on each Python version; browser and public-history jobs passed. An absolute outside-project path was rejected but incorrectly classified as UNREADABLE because relative_to raised before the containment check. Correct the ordering, classify lexical traversal explicitly, refuse symlink ancestors before resolution, and add regression tests proving rejected paths never reach the hash function. Original failing test remains unchanged. New CI pending.

## QA currency and release gate

[CI at 8944d0b](https://github.com/javad-chaharlang/EJRIS/actions/runs/47823460100): 284 passed per Python version, three Chromium tests passed, 49 commits / 578 path-object pairs / zero findings. Next increment: bind QA to canonical project-local manuscript, manifest, change log and registered input metadata; recheck before direct decision imports, resolution verification and final release. Older reports without a project snapshot require rerun. Standalone CLI registries outside the registered project are not covered by the project-local currency guarantee; source-file content behind experimental records and QA decision-package fingerprints remain open. New CI pending.

## W11 Response Center canonical support

[CI at 2cb628d](https://github.com/javad-chaharlang/EJRIS/actions/runs/47861227383): 288 passed on each Python version, three Chromium tests, 50 commits / 587 path-object pairs / zero history findings. The concurrent push run 47861207106 failed one browser wizard check because two Continue widgets appeared transiently during a file-upload rerun; add a wait for the uploaded filename and unique widget before testing enabled state. Response now uses canonical typed working evidence and manifest input reference registry; legacy alternative reference/evidence files cannot shadow them and must be migrated. Registered results take precedence over legacy result files. Scope verified applied-draft references and approved action/draft evidence to the matching reviewer comment. Bind declared local evidence file hashes/status to the response snapshot, not just registry bytes. Two-column response review and current-verification KPI display. New CI pending. Claim-level verification and formal visual acceptance remain open.

### Response integrity fixture correction

[CI at b5a0b58](https://github.com/javad-chaharlang/EJRIS/actions/runs/47894328334): 289 passed and one failed on both Python versions; three Chromium tests passed; 51 commits / 595 path-object pairs / zero history findings. Failure: the evidence test attempted a second generation of the existing response DOCX, correctly refused by the no-overwrite guard. Introduce optional synthetic fixture setup before initial response generation; verify evidence-byte mutation also prevents release. Add a separate no-overwrite regression that checks letter, package and verification report bytes remain unchanged. Production guard unchanged. Explicit versioned regeneration/recovery of stale responses remains a workflow requirement. New CI pending.


## M0 / L7 / P09 — atomic project-manifest publication

Baseline [4237f8c](https://github.com/javad-chaharlang/EJRIS/commit/4237f8c73e78715f9d7e957c05119275fba30c88): both [push CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/47905713844) and [PR CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/47905797666) passed; logs confirm 291 Python tests per version and three Chromium tests per run, history scan 51/52 commits, 598 unique path/object pairs, zero findings. No confidentiality certification is implied.

The YAML writer previously truncated an existing manifest before serialization. Publish via a private same-directory temporary file, flush/fsync, then atomic replacement; refuse a symlink destination and remove temporary files on handled failure. Regression tests inject partial serialization, fsync and replacement failures, check byte preservation and typed reload, and verify retry. UI impact: existing Wizard creation error handling receives the same OSError category; no new controls, approval decisions, or EN/FA strings. This does not prove power-loss durability of directory entries, multi-file transaction recovery, or full visual acceptance. New CI pending. Next: inspect exact new SHA and CI; continue state/audit reconciliation and versioned W11 recovery.


## M0 — validate state and audit before persistence

Baseline 72725f00: push CI 47949939073 and PR CI 47949947106 both green (295 tests per Python version, 3 Chromium tests each; 601 path/object pairs, zero automated history findings). Construct and validate the audit event before writing state in all four operations; validate proposed state instead of unchecked model_copy updates. Five synthetic regression cases cover rejected details, empty blockers and invalid initialization, preserving bytes and retry sequence. No UI controls or approval policy changed; existing validation errors remain, EN/FA and RTL unchanged. This is validation atomicity only, not a two-file crash transaction or concurrency guarantee. New CI pending; next inspect exact SHA, then address interrupted state/timeline writes and versioned W11 recovery.

## Agent Monitor — context identity and queued artifact integrity

Baseline a4e56aa: PR/push CI 48001907198 / 48001902827 successful; 300 Python tests per version, three Chromium tests, 53 commits / 604 path-object pairs / zero history findings. Read and hash context from one byte snapshot; check identity and prepared hash at approval and queue, bind the UI confirmation to the reviewed hash, and recheck saved context, prompt and schema before provider detection. Add six synthetic negative regressions. Project-scoped creation controls and task counts in Agent Monitor. No new automatic transmission or import authorization. Direct API callers without a displayed fingerprint still check the prepared hash; full transaction locking, immutable task-purpose approval, schema use-time race protection, output import snapshot and visual acceptance remain open. New CI pending.

## L6 — initial project research memory

[CI at 98bef17](https://github.com/javad-chaharlang/EJRIS/actions/runs/48003552721): both runs green, 306 Python tests per version, three Chromium tests, 55 commits / 611 path-object pairs / zero history findings. Add a real project-local SQLite note store, standard-library only, with explicit author-controlled create/edit/delete/export, casefold text search, categories and optimistic revision conflict checks. No creation on empty read; refuse source repository, symlinked working directories, nonregular or multiply linked database/sidecars. Add bilingual System navigation and a project-scoped memory page with explicit delete confirmation. No agent retrieval/transmission, automatic ingestion, cross-project transfer or evidence authority. Logical deletion and SQLite secure_delete are not forensic erasure or removal of exports/backups. Other four memory scopes, domain packs, import policy, database recovery/concurrency stress and visual/browser acceptance remain open. New CI pending.


### Memory UI serialization repair

Baseline edb0709: push CI 48012537867 and PR CI 48012545291 both failed (314 passed, 3 failed per Python version; three Chromium tests each; 620 path/object pairs, zero history findings). All failures trace to local lambda formatters retained by Streamlit AppTest under enforced serializable session state. Replace all three category formatters with a module-level function and pickle-compatible partial binding of localized string dictionaries. Preserve category IDs, EN/FA labels, project isolation, existing tests and serialization enforcement. Add two pickle round-trip regressions. New CI pending; next verify exact SHA and resume M0 state/audit recovery. Visual acceptance and full memory interaction browser coverage remain open.

## M2 increment — executable integration of declarative skill registration

Baseline 7b7282c: push/PR CI 48018363767 / 48018373791 successful; 319 Python tests per version, three Chromium tests, 57 commits / 623 path-object pairs / zero history findings. Introduce actual `src/ejris/core` SkillManifest and SkillRegistry with strict identifiers, semantic versions, compatible core API, immutable declarations, mandatory governance and explicit local registration. Ship the manuscript manifest as package data, wire it into existing task creation/queue and Agent Monitor task inventory, and require exact task coverage of the existing adapter. Independent anonymous checklist registration demonstrates generic registry reuse, not execution of a new workflow. No dynamic module loading, plugin execution or grant of permissions. Existing task/approval/workspace schema unchanged. Thirteen new contract tests; new CI pending. Generic workflow execution, provider/storage ports, domain pack, full manifest-version binding to runs and acceptance gates remain open. M0/M1 still have outstanding recovery and E2E/visual requirements; this increment is not an M2 or release certification.

## M2 increment — provider-neutral execution port

Baseline e4235b8: push CI 48022068321 passed; PR CI 48022076641 had 332 Python tests passed per version, 58 commits / 635 path-object pairs / zero history findings, but one browser test failed again on transient duplicate Continue buttons. Use stage-keyed locator and enabled/disabled filtering; preserve both missing-input negative checks and actual stage navigation. Introduce `ModelProvider`, `ProviderCapabilities`, `ProviderResult`, `ProviderError` and explicit in-process `MockProvider` in reusable core. Adapt existing Codex bridge through `CodexProvider` and call the port from the governed worker; retain existing CLI bridge tests and legacy run fields. Record provider receipt with actual provider identity and synthetic flag; validate output against the already checked schema in memory. Five new worker regressions cover successful offline review, malformed output, timeout, cancellation and no background fallback. No automatic provider selection, remote call, or approval bypass; mock is a trusted test double, not a UI-selectable scientific provider. Provider-specific schema-file use-time race, full provider/skill version binding before approval, process isolation, real offline scientific model and visual acceptance remain open. New CI pending.

## M2 increment — governed domain guidance

Baseline ae399eb: push and PR CI 48039673750 / 48039687966 passed; 337 Python tests each, three Chromium tests each, 59 commits / 646 path-object pairs / zero history findings. Add reusable declarative DomainPack/DomainRegistry and three packaged checklists: general science, AI/ML and quantum computing. Optional per-context selection in Agent Monitor, default none. Snapshot exact version/checklist inside reviewed context and prompt; approval/queue/prompt build refuse changed or unregistered packs. Reserve guidance key against custom payload impersonation. No automatic memory retrieval, scientific evidence authority, executable extensions or cross-project transmission. Twelve new tests; new CI pending. Domain checklists are authored generic review guidance, not independently validated field-specific scientific criteria or automated scientific QA. Full bilingual content, browser interaction and end-to-end/visual acceptance remain open.

## L6 increment — explicitly selected memory retrieval

Baseline 8413385: push and PR CI 48040901687 / 48040913122 successful; 349 tests per Python version, three Chromium tests, 60 commits / 659 path-object pairs / zero history findings. Resolve selected memory IDs and exact revisions in a single parameterized SQLite query against the active project only. Bound selection to three notes and 12,000 source characters; redact title/body and omit actor/time metadata. Include only explicitly selected notes in approved context; reject reserved-key impersonation. Check selected revisions and redacted content before approval, queue, worker preflight and provider invocation; unrelated note changes do not invalidate approved context. Agent Monitor supports optional version selection, freshness warnings, and disabled stale actions. Six new regression cases; new CI pending. No automatic ingestion, cross-project reuse, scientific evidence authority, or external request in tests. Existing approved historical prompts/backups are not erased by memory deletion. Final TOCTOU gap and broader context-source/approval binding, multi-scope memory, visual and E2E acceptance remain open.

## M2 increment — reusable workflow state policy

Baseline 9b89ddd: push/PR CI 48075157055 / 48075171358 passed, 367 Python tests per version, five Chromium tests, 66 commits / 694 path-object pairs / zero automated history findings. Earlier memory selection and release/download/restart corrections are included in this baseline. Introduce immutable provider/domain-independent WorkflowDefinition validating state identities, edge coverage, terminal reachability, explicit blocking and exact prior-state resume. Existing manuscript graph now composes this core and ProjectStateService uses it for persisted transitions; navigation shares the state ordering. Preserve normal graph and intentional rework edges. Fix NEW blocking/resume inconsistency; require explicit block command, not direct transition into BLOCKED. Audit Timeline shows read-only structural targets, not authorization. Twelve new tests including independent checklist graph, invalid graphs and persistent recovery. New CI pending. This is a state-policy extraction, not a fully generic task executor, dependency scheduler, crash transaction or scientific approval mechanism. M0/M1/M2/M3 gates remain open where not independently certified.

## M2 increment — governed task dependencies

Baseline 07d209b: push/PR CI 48149331357 / 48149346614 successful; 387 tests per Python version, six Chromium tests, installed wheel smoke, 73 commits / 732 path-object pairs / zero automated history findings. Earlier release publication/recovery and installed-launcher corrections are included. Add reusable immutable TaskDependencyGraph and explicit same-project prerequisite selection in Agent Monitor, default empty. Validate transitive dependency graph at creation, reject unknown/foreign/cyclic prerequisites, require recorded IMPORTED task/run plus passing validation and explicit import approval before context preparation, approval, queue and worker invocation. Store prerequisite run identity snapshot in local context manifest only, never automatically transmit prerequisite output. Retry retains dependencies; no automatic execution or replacement of failed prerequisite IDs. Twelve new tests; new CI pending. Existing recorded import status is not independent proof of scientific validity or destination artifact integrity. General-purpose durable scheduler, transaction locking, complete approval-source binding, retry substitution policy, advanced memory scopes and visual/E2E acceptance remain open. No merge or release authorization implied.

## Agent output integrity — exact validation and approval binding

Baseline c5e4cff: push/PR CI 48242786774 / 48242793560 successful; 412 tests per Python version, six Chromium tests, Linux and Windows installed-wheel smoke, 81 commits / 781 path-object pairs / zero automated history findings. Earlier storage, queue publication/recovery, native Windows install and anonymous installed-wheel manuscript rehearsal included. Record validated-output and validation-report byte hashes on the run, check both with report normalized output, bind explicit import approval to combined fingerprint and verify its decision receipt. Agent Monitor displays exact JSON with fingerprint-scoped acknowledgement; workflow validates a single output snapshot before handler mutation; mark_imported rechecks. Six regressions for byte tampering before and after approval, stale displayed fingerprint, empty actor, altered receipt, successful staged import and legacy unbound output. Legacy pending runs require a new validation run, not inferred approval. Historical imported runs remain readable. New CI pending. This is not a transaction spanning handler writes, audit event and import state; concurrency/recovery and current source-scientific consistency still need review. No external model request or private data in tests.

## M2 increment — context currency at output gates

Baseline `457fbbec`: [PR CI 48250811487](https://github.com/javad-chaharlang/EJRIS/actions/runs/48250811487) successful. Issue #2 increment: validate exact task/queued context bytes, identity, policy, selected domain/memory and prerequisite snapshot, contained non-symlink source hashes at review/approval and before import handlers. Reject stale or missing context without renewing approval. Eight synthetic negative cases plus existing unchanged-context positive rehearsal. Historical imported runs remain readable. Post-handler receipt check intentionally does not repeat source currency checks because handlers may update those sources. This is preflight, not a transaction, and does not prove independent scientific accuracy or prevent concurrent source mutation. CI on the new head pending; crash-safe import and final acceptance remain open.

## W11 recovery evidence — after response DOCX publication

Baseline `99e67981`: exact [draft PR CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/48812714799) passed on Python 3.11/3.12 (458 tests each), eight Chromium checks, and Linux/Windows installed-wheel smoke. That runtime publishes a complete response DOCX without overwrite and atomically replaces a validated workbook; neither is a transaction spanning the document, workbook, report, and workflow state.

The synthetic Orchestrator regression here interrupts the workbook save after Generate published the DOCX and its generation report. The previous workbook and the new, readable DOCX survive. The project is still in Response Preparation; Generate cannot overwrite the letter. After the failure condition is removed, the existing Verify response action checks the exact DOCX, refreshes the workbook and moves to unsigned Visual QA. It records verification, not a fabricated successful generation event. The current report hashes match; no human QA or release approval is written. This covers that specific interruption, not all transaction boundaries, concurrent writers, desktop Office, or the private pilot. User-facing controls and production code are unchanged.

## Response Letter Center — keep reviewer selection valid

The single-select reviewer segment permitted deselection. The framework deserializes this to no value; the exact Response Letter Center renderer then built an empty comment list and raised `StopIteration` before showing Verify. The fix requires a selection and safely uses the first visible reviewer for a stale/empty value. This is navigation only: it does not change available Orchestrator actions, scientific decisions, or approvals. A Chromium regression presses the current reviewer segment in the installed Studio flow, checks the response remains visible, and performs normal verification into unsigned Visual QA using only the anonymous test fixture. The local focused render probe used the real Streamlit deselection serializer; the hosted browser check has not yet run for this increment.


## M0 / P01 / L1 — fail-closed artifact download preparation

Baseline `da55fb7241e3148bb7d85148bb425ce86f0609b5`: [push CI 48957225392](https://github.com/javad-chaharlang/EJRIS/actions/runs/48957225392) and [PR CI 48957230345](https://github.com/javad-chaharlang/EJRIS/actions/runs/48957230345) completed successfully. Six PR job logs confirm 478 tests per Python version, 12 Chromium tests, Linux/Windows installed-wheel smoke, and 102 commits / 879 path-object pairs / zero automated history findings. The approved preview blob `11800ec5fed1044d6d6c69b5e541f6bc79751620` matches main, development and the exact history allowlist.

The shared Studio download helper previously read and passed real artifact bytes to Streamlit even when a caller had disabled the control (for example a stale verification). It also allowed an OSError during reads to escape and abort rendering. Disabled controls now perform no file inspection or read, and receive only empty bytes. Missing/unreadable artifacts stay disabled; read errors show a generic EN/FA warning without the exception text. Valid enabled downloads retain exact file bytes. Five synthetic regression cases cover these behaviors. A local isolated pytest probe (Python 3.13, exact helper body, mocked widgets; not a full Streamlit run) reproduced three failures on the old body and passed all five on the corrected body. No approval or release gate is relaxed. New exact-SHA CI pending. This change does not certify Streamlit media URL revocation, enabled-path containment, complete transaction recovery, visual acceptance or private pilot. Next: verify CI, review state/timeline interruption recovery and enabled download path policy.

## M0 / P01 / L1 — confine every Studio download to its active project

Baseline `76936c7`: push and PR CI both passed on the exact head (483 tests per Python version, 12 Chromium browser tests, Linux and Windows installed-wheel smoke; public-history scan 103/104 commits, 883 unique path/object pairs, zero findings). The active Studio download helper and the retained legacy helper accepted any readable path; the former did not bind the path to the selected project, and the latter read bytes without checking disabled state. A symlinked output directory or artifact, or an outside-project path, could therefore be exposed through a local download control.

The shared download boundary now requires the active project root, rejects parent traversal, outside-project paths and symlink components, and only reads a regular file after validation. Both current v9 pages and retained legacy page helpers use this same implementation. Disabled, missing, and unreadable artifacts remain disabled; the existing English/Persian generic read warning is preserved. Four synthetic regressions cover the legacy wrapper's outside path, symlinked artifact, symlinked parent directory and parent traversal; existing valid-byte, disabled, missing and bilingual read-failure tests remain. UI impact: download labels and approval state are unchanged; unauthorized/missing paths render disabled and the existing generic localized warning, with no exception details. No workflow gate is relaxed.

This path validation does not eliminate a malicious concurrent symlink swap between validation and the file read, nor does it revoke bytes after Streamlit has received them. CI for the new exact SHA is pending; visual screenshot inspection and private pilot remain separate human gates. Next: verify CI, then continue crash-recovery reconciliation for the state/audit pair and the remaining W11/M3 acceptance checks.

## M0 / L7 / P09 — journaled project-state and audit recovery

Baseline `5de16ef`: both [push CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/48975199970) and [PR CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/48975204225) passed on the exact SHA: 487 tests per Python version, 12 Chromium tests, Linux and Windows installed-wheel smoke; public-history scans covered 104/105 commits and 896 unique path/object pairs with zero findings.

The state service previously replaced `project_state.json` before appending its corresponding JSONL audit event. A process interruption or timeline write failure could therefore leave state ahead of the audit sequence; only the final release transition had a narrow recovery path. Timeline append was also a direct in-place write, so an interrupted line could become unreadable.

Add a private, same-workspace pending transaction containing the exact prior state, proposed state, operation kind and confidentiality-safe event before either persisted side changes. State and timeline publication use same-directory temporary files, file flush/fsync and atomic replacement; POSIX directory entries are fsynced. The journal is operation-aware: published state+event pairs clear idempotently; incomplete initialization is removed; incomplete non-release transitions/blocks roll back to the last audited state. A RELEASED transition is left to the explicit exact-approval recovery path, which validates the saved approval and preceding approval event. A `record_event` whose state was advanced but whose audit event is missing remains pending and blocks further writes; its owning domain workflow must revalidate evidence before repair. Legacy or inconsistent pending records require manual review. Generic loading never synthesizes arbitrary domain audit events.

Eight synthetic regression cases cover interrupted initialization, state publication failure, timeline publication failure across transition/block/record-event, failure after timeline replacement, mismatched state, and confidentiality-tampered journal details. UI impact: no new controls, labels or approvals; recovery runs on the next project load/timeline access, and mismatches surface through existing redacted error handling. EN/FA strings and RTL behavior are unchanged. No scientific or release gate is relaxed.

Limitations remain explicit: this is crash recovery, not cross-process writer locking; concurrent writers are still outside the guarantee. POSIX directory fsync is used where supported and skipped on Windows. The journal and project records remain private local workspace files. New exact-SHA CI is pending; visual screenshot inspection, scientific approval and private pilot remain separate human gates. Next: verify both CI runs and failure-injection tests, then continue M0 concurrency/recovery review and outstanding M3 visual/install acceptance.


## CI repair note — duplicate recovery-test parametrization

The exact-SHA push and PR runs for `fadc504` completed with regression collection errors in both Python versions: the replacement recovery test retained the original `pytest.mark.parametrize('operation', ...)` decorator and added it a second time. Pytest collected the other 478 cases but stopped before executing the suite. This was a test-authoring/collection error, not a runtime assertion failure. The browser suite still passed 12/12 on both runs; Linux and Windows wheel smoke passed; history hygiene reported zero findings (106 push commits / 107 PR commits, 902 unique path/object pairs). The repair removes only the duplicate decorator; all eight recovery regression cases and all existing assertions remain unchanged. The next exact-SHA CI must re-run the full Python 3.11/3.12 suites before the recovery change is accepted.


## CI repair note — operation-aware recovery policy

The exact-SHA runs for `a8a67ac` passed 493 tests and failed two domain-gate regressions in both Python versions. First, the generic timeline validator raised before the release service could perform its exact-approval check when the approval event was absent. Second, rolling back a failed audit-only `record_event` erased the pending marker, allowing the agent-import repair path to treat a failed timeline append as a pre-append interruption. The journal now records the operation kind: RELEASED transitions are deferred to explicit approval-bound recovery; pending audit-only events remain visible as a sequence gap and block further writes; only initialization and ordinary transition/block operations use generic rollback. Eight synthetic state-service regression cases remain, including a new pending-record-event guard. Existing release and agent-import tests remain unchanged and must pass on both Python versions.


## UI visual audit — state-based next-action localization

Inspected the synthetic Chromium artifact from `69a7f748` (dashboard empty/English/Persian, Revision Studio, Wizard identity/required-inputs). The layout hierarchy and light desktop spacing are consistent with the approved shell; the empty dashboard correctly shows unavailable metrics as em dashes rather than fabricated values. The Persian dashboard exposed one actionable RTL defect: the dynamic `next_required_action` remained English in both the main banner and sidebar because it was persisted as workflow guidance text rather than a localized UI label. Added state-keyed EN/FA guidance in `ui/i18n.py`, applied it to both surfaces, and added coverage for every workflow state plus a browser assertion that the Persian screen contains the Persian action and not the English source string. The browser artifact now also captures narrow and dark-preference variants of the synthetic Persian dashboard. Dark-mode appearance remains subject to screenshot inspection; no visual acceptance is inferred from capture success alone.


## M0 / P09 — cross-process project-state serialization

Baseline `beba8ef`: both push and PR CI passed on the exact head (Python 3.11/3.12 regression, Chromium browser, Linux/Windows installed-wheel smoke, public-history hygiene). The journaled state/audit pair still lacked a writer lock: two Studio/CLI processes could read the same sequence and race to publish, and a reader could inspect a half-published pair while recovery was underway.

Add a persistent workspace lock file using OS advisory locking (`flock` on POSIX, byte-range locking on Windows), with same-instance/thread reentrancy, bounded wait, no age-based stale-lock deletion, and fail-closed symlink/path checks. Hold the lock through pending-journal recovery, state/timeline reads and domain-specific release/template recovery. At commit, compare the exact prior state and audited timeline snapshot while locked; a stale writer is rejected instead of overwriting a concurrent transition. Two synthetic regressions exercise separate-process exclusion and simultaneous stale transitions. The lock file is workspace metadata, not a Git artifact or audit event. Lock contention returns a retryable timeout; a killed process releases the OS lock automatically. This does not yet serialize every other project artifact/workbook/DOCX writer, and multi-file publication remains journal-recoverable rather than a single filesystem transaction. New exact-SHA CI pending; dark-mode visual inspection, W11 full-package reconciliation and private pilot remain open.


## CI repair — project-state concurrency gate

The first exact-commit run for `62f0ea9` exposed two issues. The separate-process test used Python `spawn`, which is incompatible with the repository's wrapped pytest entrypoint; it now uses a small child interpreter and filesystem handshakes. A final-release fault-injection test also revealed that a mocked/failed audit append could return without writing while the state service cleared its pending journal. The writer now rereads the timeline and retains the journal unless the exact event is present. The release regression now asserts that the audit gap remains pending and the project cannot advance. No recovery is inferred and no approval is synthesized. The original 513-test run had 511 passes and two failures; the next exact-SHA CI must pass both Python versions, browser, wheel and history checks before this lock increment is accepted.


## M0 concurrency gate — exact-SHA acceptance

The repair commit `e7a3da2` passed both push and PR workflows on the exact head: Python 3.11 and 3.12 regressions, Chromium browser suite, Linux and Windows installed-wheel smoke, and public-history hygiene. The process-exclusion test now uses a child interpreter; stale simultaneous transitions are rejected; a silent/missing audit append retains the pending journal and prevents project progression. The process lock is released by the operating system on process exit; it is not an age-expiring lock file. This closes the scoped project-state concurrency increment, not a global lock for DOCX/workbook/artifact writers.

## M3 visual QA — isolate workspace paths in RTL interfaces

Inspection of the synthetic desktop, narrow and dark Persian dashboard screenshots showed that local filesystem paths inherited RTL direction in both the sidebar workspace input and project-context metadata. The path could appear visually reordered/truncated even though the stored path was correct. Apply explicit LTR direction/alignment to workspace path inputs and isolate the displayed path in a `bdi dir="ltr"` element while retaining the surrounding localized text direction. Add Chromium assertions for computed input direction/alignment and visible isolated path. No workspace value, path, privacy, or navigation behavior changes. New exact-SHA CI pending; dark-mode review of all workflow pages and full private pilot remain open.


## M3 RTL path fix — CSS scope correction

The first browser check for `e29de00` confirmed that the `bdi` metadata path rendered, but the sidebar input remained RTL: the style block emitted through the HTML component did not override the sidebar widget. Move the LTR rule into the shared base theme stylesheet, where it applies to both the persistent sidebar workspace field and the new-project workspace field. Keep the metadata path in an HTML-isolated `bdi` inside the normal Markdown container. Browser assertions continue to verify computed CSS and the visible path. Exact-SHA CI pending.


## M3 RTL path fix — stable widget containers

The shared theme rule based on Streamlit's generated widget key class did not match the actual sidebar input in the Chromium run. Give the two filesystem path inputs explicit keyed container wrappers and target those stable wrapper classes from the base stylesheet. The actual widget keys and session-state names remain unchanged. The next browser run must confirm computed LTR direction/alignment on the sidebar field and the new-project wizard field, plus the isolated path metadata. Exact-SHA CI pending.


The follow-up browser assertion now also navigates the synthetic intake wizard to Step 5 and verifies that the new-project workspace path field is LTR aligned. This complements the persistent sidebar field and project-context `bdi` checks.


## M2 — non-gap agent import replay fence

Baseline `d35f85a`: exact [push CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/49002789618) and [PR CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/49002794252) succeeded. The existing note and semantic-QA handlers append to local lists before marking import complete; retries after interruption could duplicate findings. Other non-gap handlers also have no general rollback contract.

Serialize the public import entry point with a project-scoped registry lock. For non-gap imports, after exact approval/source preflight and audit-continuity checks, create an exclusive, fsynced local pending marker containing only project/task/run identifiers, output fingerprint and prior audit sequence. Preserve it on any handler/status/audit failure, including silent status failure. Clear it only after checking imported task/run status and the unique matching completion event in a continuous timeline. An unresolved marker blocks subsequent imports, with a bilingual warning and disabled import button in Agent Monitor. Existing partial-gap recovery is retained. Five synthetic cases cover normal note import, failure after data write, before status, silent status, and stale context before the fence; no real article or live provider is used.

This is deliberately fail-closed, not a fully atomic multi-file transaction, automatic rollback, or general repair mechanism. An interruption before the first handler write can also require manual reconciliation. The local marker must not be deleted to force replay; inspect the exact output, destination bytes, statuses and audit under an authorized maintenance procedure. Direct internal status APIs, unrelated artifact writers, legacy lock expiry and hostile concurrent filesystem mutation are outside this increment's guarantee. The next increment should provide narrowly evidence-bound reconciliation and extend failure-injection coverage to other handlers. New exact-SHA CI pending. No scientific or release approval inferred.


## M2 — evidence-bound reconciliation of append imports

Baseline `ee17b896`: both exact-SHA [push CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/49014995225) and [PR CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/49015004511) passed all six checks. Add explicit reconciliation for the three append-only note/reference/semantic-QA lanes when the handler completed and its exact audit receipt exists but both task and run are still approved. The schema-2 pending marker binds the actor, output and prior audit sequence. Handler events now bind the exact run, approved fingerprint and destination-byte digest. The recovery path verifies the current approved output and source context, exact marker and actor, appended records, destination digest, continuous audit ending at the handler receipt and absence of a pending state transaction. It finalizes status without executing the handler again, then verifies completion before clearing the fence. Agent Monitor exposes a bilingual explicit recovery control; rejection leaves the marker in place.

Eight synthetic cases exercise the note lane: valid recovery, altered destination/source/output, different actor, missing receipt, legacy marker and intervening audit event. Other append lanes share the guard but do not yet have dedicated recovery tests. Old schema-1 markers, split status, interruptions before the handler audit, other handlers and unrelated concurrent writers still require manual reconciliation. This is not a full rollback mechanism; no source or approval is inferred. Exact-SHA CI for this increment is pending.


## M2 — recovery coverage expanded to all append lanes

The next exact-SHA regression increment extends the evidence-bound recovery tests beyond general research notes. Synthetic failure-injection tests now exercise both reference-need analysis and semantic-QA findings, each in a successful no-replay recovery and a tampered-destination rejection case. The tests verify that successful reconciliation changes only task/run completion state and clears the marker, while tampered destinations retain the marker and approved task status. No real manuscript, provider, or scientific evidence is used. Exact-SHA CI pending.


## CI repair — distinguish altered append bytes from missing audit receipt

The first exact-SHA run for `0cc55c0` found two expected tamper-case assertion mismatches (Python 3.12: 530 passed, 2 failed). The recovery guard correctly rejected the altered destination because its byte digest no longer matched the recorded append receipt, but the diagnostic was the broader exact-receipt message. Split out the destination-digest check and assert its explicit fail-closed diagnostic. No guard is weakened; the changed artifact remains unreconciled and the marker remains in place. Python 3.11 and Chromium were still running when this repair was prepared; their exact-SHA outcomes must be inspected separately. New exact-SHA CI pending.


## M2 — append-import finalization checkpoints

Baseline `9c412b4`: both exact [push CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/49016637706) and [PR CI](https://github.com/javad-chaharlang/EJRIS/actions/runs/49016643655) passed all six checks. Extend evidence-bound append reconciliation to an imported run with approved task, both statuses imported but completion audit absent, and both statuses/audit imported with marker cleanup interrupted. Hold the project import and per-task finalization locks throughout recovery. Validate current source and exact approved output, marker actor/identity, destination digest and the immediately following handler receipt; a pre-existing completion event must be exact and uniquely positioned. Complete only missing task status/audit or remove the verified marker; never replay the handler or rewrite an imported run. Keep the bilingual recovery action available for these states. Six synthetic cases exercise the three checkpoints with unchanged and altered destination bytes. The earlier reference and semantic-QA tests remain. Exact-SHA CI pending. This increment does not repair a pending project-state audit transaction, unsupported handlers, pre-handler receipts or hostile external file changes. Human scientific and release approvals remain unchanged.
