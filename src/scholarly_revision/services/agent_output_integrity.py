"""Bind local human output decisions to the validated artifact bytes."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scholarly_revision.models.agent_run import AgentAuthorDecision, AgentRun, AgentRunStatus
from scholarly_revision.models.agent_task import AgentTask
from scholarly_revision.services.agent_run_registry import AgentRunRegistry


@dataclass(frozen=True, slots=True)
class ValidatedOutputSnapshot:
    data: dict[str, Any]
    output_sha256: str
    report_sha256: str

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(
            (self.output_sha256 + ':' + self.report_sha256).encode('ascii')
        ).hexdigest()


def _read_object(root: Path, path: Path) -> tuple[dict, str]:
    if not path.is_relative_to(root) or not path.resolve().is_relative_to(root):
        raise ValueError('agent output artifact outside project')
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError('agent output artifact is a symbolic link')
    if not path.is_file():
        raise ValueError('agent output artifact missing')
    raw = path.read_bytes()
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError('agent output artifact must be a JSON object')
    return obj, hashlib.sha256(raw).hexdigest()


def validated_output_snapshot(registry: AgentRunRegistry, task: AgentTask, run: AgentRun,
                              *, require_approval: bool = False) -> ValidatedOutputSnapshot:
    if (task.active_run_id != run.run_id or run.task_id != task.task_id
            or run.project_id != task.project_id or run.validation_passed is not True):
        raise ValueError('agent run identity or validation is inconsistent')
    if not run.validated_output_sha256 or not run.validation_report_sha256:
        raise ValueError('validated output fingerprint missing; repeat validation through a new run')
    directory = registry.run_dir(run.run_id)
    data, output_hash = _read_object(registry.root, directory / 'validated_output.json')
    report, report_hash = _read_object(registry.root, directory / 'validation_report.json')
    if (output_hash != run.validated_output_sha256 or report_hash != run.validation_report_sha256
            or report.get('valid') is not True or report.get('normalized_output') != data):
        raise ValueError('validated output or validation report changed; new review required')
    snapshot = ValidatedOutputSnapshot(data, output_hash, report_hash)
    if require_approval:
        if (run.status is not AgentRunStatus.APPROVED
                or run.author_decision is not AgentAuthorDecision.APPROVE_IMPORT
                or not run.author_decision_by or not run.author_decision_at
                or run.approved_output_fingerprint != snapshot.fingerprint):
            raise PermissionError('exact validated output requires explicit APPROVE_IMPORT')
        decision, _ = _read_object(registry.root, directory / 'author_decision.json')
        if (decision.get('decision') != AgentAuthorDecision.APPROVE_IMPORT.value
                or decision.get('decision_maker') != run.author_decision_by
                or decision.get('decision_timestamp') != run.author_decision_at.isoformat()
                or decision.get('approval_inferred') is not False
                or decision.get('output_fingerprint') != snapshot.fingerprint):
            raise PermissionError('agent output decision receipt is inconsistent')
    return snapshot
