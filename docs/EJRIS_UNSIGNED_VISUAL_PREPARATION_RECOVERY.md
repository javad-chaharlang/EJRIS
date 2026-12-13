# Recovering an interrupted unsigned Visual QA preparation

This is a local service operation, not a Studio button or CLI command. It repairs
only the audit entry for preparing an **unsigned** Visual QA template. It does
not open files in desktop Word/Excel, record visual decisions, advance to Ready
for Release, authorize W12, or submit anything.

## Supported retry

Use the same project workspace and the same named preparation actor. Invoke
this only if `OrchestratorService.prepare_visual_qa` published the unsigned
template and the project-state update, but was interrupted before the
`VISUAL_QA_TEMPLATE_PREPARED` audit event was published:

```python
from scholarly_revision.services.orchestrator_service import OrchestratorService

service = OrchestratorService(workspace_root)
service.recover_unsigned_visual_template_preparation(
    project_root, actor=original_preparation_actor,
)
```

The service checks the registered project and Visual QA state, current
workflow evidence, and the original template digest in the pending journal.
The template must still be unsigned and match the five exact current output
files. The retry appends only the exact pending preparation event and clears
the journal. It does not rewrite the template, output files, existing
decisions, registry, or state. If interrupted after the audit append, the
next load clears the completed pending entry without appending a duplicate.

## Stop and retain the evidence

Older pending records without a recorded template digest, or interruptions
before the pending journal or corresponding state update was durably written,
are outside this recovery path. If the actor, files, template, timeline, or
project identity differ, leave them untouched and route the project for
manual review. Do not edit the journal, replace the template, or invent an
approval to resume. This is a local single-writer operation, not a guarantee
for concurrent writers or power loss.
