'''Prepare, import, and validate explicit manual visual-QA decisions.'''

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

from scholarly_revision.models.release import (
    MANUAL_VISUAL_QA_ARTIFACTS, ManualVisualQARecord,
)
from scholarly_revision.services.gap_analysis_service import read_json, write_json
from scholarly_revision.services.project_workspace import sha256_file


@dataclass(frozen=True, slots=True)
class ManualVisualQAEvaluation:
    passed: bool
    reason: str
    record: ManualVisualQARecord | None
    record_path: Path


def _artifact_paths(root: Path) -> dict[str, Path]:
    return {
        name: root / 'outputs' / name
        for name in MANUAL_VISUAL_QA_ARTIFACTS
    }


def stale_approved_visual_review(root: Path) -> tuple[bytes, tuple[str, ...]] | None:
    """Find a complete previously approved review whose exact outputs have drifted."""
    audit = root / 'audit'
    outputs = root / 'outputs'
    receipt = audit / 'manual_visual_qa_decisions.json'
    if audit.is_symlink() or outputs.is_symlink() or receipt.is_symlink():
        return None
    try:
        prior = receipt.read_bytes()
        record = ManualVisualQARecord.model_validate_json(prior)
        if not record.all_approved:
            return None
        artifacts = _artifact_paths(root)
        if any(path.is_symlink() or not path.is_file() for path in artifacts.values()):
            return None
        changed = tuple(
            decision.artifact_name for decision in record.decisions
            if sha256_file(artifacts[decision.artifact_name]) != decision.artifact_sha256
        )
    except (OSError, ValueError):
        return None
    return (prior, changed) if changed else None


def preserve_visual_review_receipt(root: Path, receipt: bytes) -> str:
    """Save exact previous receipt bytes without replacing existing history."""
    audit = root / 'audit'
    history = audit / 'manual_visual_qa_history'
    digest = sha256(receipt).hexdigest()
    archive = history / f'{digest}.json'
    if audit.is_symlink() or history.is_symlink() or archive.is_symlink():
        raise ValueError('visual review history must not use symbolic links')
    history.mkdir(exist_ok=True)
    try:
        fd = os.open(archive, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if archive.is_symlink() or archive.read_bytes() != receipt:
            raise ValueError('existing visual review history is not the exact receipt')
    else:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(receipt)
            stream.flush()
            os.fsync(stream.fileno())
    return digest


def prepare_manual_visual_qa_template(project_root: str | Path) -> Path:
    '''Create an unapproved template; no inspection result is inferred.'''

    root = Path(project_root).expanduser().resolve()
    paths = _artifact_paths(root)
    missing = [name for name, path in paths.items() if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            'manual visual-QA artifacts are missing: ' + ', '.join(missing)
        )
    destination = root / 'working' / 'manual_visual_qa_decision_template.json'
    if destination.exists():
        raise FileExistsError(
            f'manual visual-QA decision template already exists: {destination}'
        )
    return write_json(destination, _unsigned_template_payload(paths))


def _unsigned_template_payload(paths: dict[str, Path]) -> dict[str, Any]:
    return {
        'schema_version': 1,
        'decisions': [{
            'artifact_name': name,
            'artifact_sha256': sha256_file(paths[name]),
            'opened_successfully': None,
            'repair_warning_present': None,
            'layout_acceptable': None,
            'highlights_verified': None,
            'tables_and_captions_acceptable': None,
            'clean_highlight_text_equivalence_confirmed': None,
            'reviewer_notes': '',
            'decision_maker': '',
            'decision_timestamp': None,
            'decision': '',
        } for name in MANUAL_VISUAL_QA_ARTIFACTS],
    }


def exact_unsigned_visual_template(root: Path) -> tuple[Path, str]:
    """Bind the unmodified unsigned template to the five current local outputs."""
    destination = root / 'working' / 'manual_visual_qa_decision_template.json'
    artifacts = _artifact_paths(root)
    if any(path.is_symlink() or path.parent.is_symlink() or not path.is_file()
           for path in (destination, *artifacts.values())):
        raise ValueError('unsigned visual template and artifacts must be regular local files')
    raw = destination.read_bytes()
    if json.loads(raw) != _unsigned_template_payload(artifacts):
        raise ValueError('unsigned visual template does not match the five current artifacts')
    return destination, sha256(raw).hexdigest()


def import_manual_visual_qa_decisions(
    project_root: str | Path,
    decision_file: str | Path | dict[str, Any],
) -> ManualVisualQARecord:
    '''Import explicit decisions after validating scope and artifact identity.'''

    root = Path(project_root).expanduser().resolve()
    payload = (
        read_json(decision_file)
        if isinstance(decision_file, (str, Path)) else decision_file
    )
    record = ManualVisualQARecord.model_validate(payload)
    paths = _artifact_paths(root)
    for decision in record.decisions:
        artifact = paths[decision.artifact_name]
        if not artifact.is_file():
            raise FileNotFoundError(
                f'manual visual-QA artifact is missing: {artifact}'
            )
        if sha256_file(artifact) != decision.artifact_sha256:
            raise ValueError(
                f'manual visual-QA decision is stale for {decision.artifact_name}'
            )
    write_json(
        root / 'audit' / 'manual_visual_qa_decisions.json',
        record.model_dump(mode='json'),
    )
    return record


def evaluate_manual_visual_qa(
    project_root: str | Path,
) -> ManualVisualQAEvaluation:
    '''Evaluate only an imported decision record against current artifacts.'''

    root = Path(project_root).expanduser().resolve()
    record_path = root / 'audit' / 'manual_visual_qa_decisions.json'
    if not record_path.is_file():
        return ManualVisualQAEvaluation(
            passed=False,
            reason='No explicit manual visual-QA decision record was imported.',
            record=None,
            record_path=record_path,
        )
    try:
        record = ManualVisualQARecord.model_validate(read_json(record_path))
        paths = _artifact_paths(root)
        for decision in record.decisions:
            artifact = paths[decision.artifact_name]
            if not artifact.is_file():
                raise FileNotFoundError(
                    f'manual visual-QA artifact is missing: {artifact}'
                )
            if sha256_file(artifact) != decision.artifact_sha256:
                raise ValueError(
                    f'manual visual-QA decision is stale for '
                    f'{decision.artifact_name}'
                )
    except Exception as exc:
        return ManualVisualQAEvaluation(
            passed=False,
            reason=f'{type(exc).__name__}: {exc}',
            record=None,
            record_path=record_path,
        )
    if not record.all_approved:
        return ManualVisualQAEvaluation(
            passed=False,
            reason='One or more explicit manual visual-QA decisions are REJECTED.',
            record=record,
            record_path=record_path,
        )
    return ManualVisualQAEvaluation(
        passed=True,
        reason='All five current artifacts have explicit APPROVED decisions.',
        record=record,
        record_path=record_path,
    )
