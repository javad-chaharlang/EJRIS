'''Resolve linked support from existing project-local registries, never from AI output.'''
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from scholarly_revision.models.evidence import EvidenceRecord
from scholarly_revision.models.reference import ReferenceRecord
from scholarly_revision.models.revision_draft import RevisionDraft
from scholarly_revision.services.config_loader import load_project_manifest
from scholarly_revision.services.gap_analysis_service import read_json


def _registry(root: Path, path: Path, keys: tuple[str, ...], identity: str) -> dict[str, dict]:
    # Refuse symlink escapes, including a symlinked registry directory.
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError('linked support registry is outside the project or a symbolic link')
    if not path.is_file():
        return {}
    raw = read_json(path)
    if isinstance(raw, dict):
        raw = next((raw[key] for key in keys if key in raw), None)
    if not isinstance(raw, list):
        raise ValueError('linked support registry must contain a list')
    result = {}
    for item in raw:
        if not isinstance(item, dict) or not isinstance(item.get(identity), str) or not item[identity].strip():
            raise ValueError('linked support registry contains an invalid identity')
        if item[identity] in result:
            raise ValueError('duplicate linked support registry identity: ' + item[identity])
        result[item[identity]] = item
    return result


def linked_support_snapshot(root: Path, draft: RevisionDraft) -> dict[str, Any]:
    """Record metadata and its fingerprint; verification is recorded, not independently inferred."""
    root = root.resolve()
    rows = []
    if draft.evidence_ids:
        records = _registry(root, root / 'working' / 'evidence_records.json',
                            ('evidence_records', 'evidence', 'records'), 'evidence_id')
        for identity in sorted(draft.evidence_ids):
            if identity not in records:
                raise ValueError(f'{draft.draft_id} references unknown evidence ID: {identity}')
            record = EvidenceRecord.model_validate(records[identity])
            if record.related_comment_ids and not set(record.related_comment_ids).intersection(draft.comment_ids):
                raise ValueError(f'{draft.draft_id} evidence is linked to a different comment: {identity}')
            rows.append({'kind': 'Evidence', 'id': identity, 'title': record.title,
                         'status': record.status.value, 'verified': record.status.value == 'VERIFIED',
                         'record': record.model_dump(mode='json')})
    if draft.reference_ids:
        manifest = load_project_manifest(root / 'config' / 'project_manifest.yaml')
        name = manifest.input_files.reference_registry
        records = (_registry(root, root / 'input' / name, ('references', 'records'), 'reference_id')
                   if name else {})
        for identity in sorted(draft.reference_ids):
            if identity not in records:
                raise ValueError(f'{draft.draft_id} references unknown reference ID: {identity}')
            record = ReferenceRecord.model_validate(records[identity])
            if record.requested_by_comment_ids and not set(record.requested_by_comment_ids).intersection(draft.comment_ids):
                raise ValueError(f'{draft.draft_id} reference is linked to a different comment: {identity}')
            rows.append({'kind': 'Reference', 'id': identity, 'title': record.title or '',
                         'status': 'VERIFIED' if record.bibliographic_verified else 'UNVERIFIED',
                         'verified': record.bibliographic_verified,
                         'record': record.model_dump(mode='json')})
    digest = (hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False,
                                      separators=(',', ':')).encode('utf-8')).hexdigest()
              if rows else None)
    return {'sha256': digest, 'verified': all(row['verified'] for row in rows),
            'records': [{key: value for key, value in row.items() if key != 'record'} for row in rows]}
