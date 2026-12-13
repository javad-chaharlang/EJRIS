'''Validated persistent state transitions and append-only audit timeline.'''

from __future__ import annotations

import errno
import json
import os
import stat
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

from scholarly_revision.models.project_state import (
    ProjectAuditEvent, ProjectState, ProjectStateRecord,
)
from scholarly_revision.manuscript_workflow import MANUSCRIPT_WORKFLOW


NEXT_ACTION = {
    ProjectState.NEW: 'Begin local project intake.',
    ProjectState.INTAKE_PENDING: 'Complete and validate required DOCX intake.',
    ProjectState.INTAKE_REVIEW: 'Resolve intake warnings and confirm comment boundaries.',
    ProjectState.GAP_ANALYSIS_PENDING: 'Prepare and import a source-grounded gap analysis.',
    ProjectState.PLAN_APPROVAL: 'Record an explicit decision for every revision action.',
    ProjectState.REVISION_DRAFTING: 'Prepare and import exact revision text drafts.',
    ProjectState.TEXT_APPROVAL: (
        'Approve every exact draft, then approve each reviewer-comment package '
        '(response plus linked changes).'
    ),
    ProjectState.REVISION_APPLICATION: 'Apply and verify approved text on versioned copies.',
    ProjectState.SCIENTIFIC_QA: 'Run deterministic scientific QA and resolve blockers.',
    ProjectState.RESPONSE_PREPARATION: 'Prepare, generate, and verify the response letter.',
    ProjectState.VISUAL_QA: 'Inspect every required artifact and record explicit decisions.',
    ProjectState.READY_FOR_RELEASE: 'Record final human approval and build the release package.',
    ProjectState.RELEASED: 'No action required; the immutable release is recorded.',
    ProjectState.BLOCKED: 'Resolve the listed blockers before resuming the prior state.',
}

# Compatibility inventory only. The immutable workflow definition is authoritative.
TRANSITIONS: dict[ProjectState, set[ProjectState]] = {
    state: ({ProjectState(target) for target in MANUSCRIPT_WORKFLOW.allowed_targets(state.value)}
            | ({ProjectState.BLOCKED} if state.value in MANUSCRIPT_WORKFLOW.blockable_states else set()))
    for state in ProjectState if state is not ProjectState.BLOCKED
}
TRANSITIONS[ProjectState.BLOCKED] = {ProjectState(state) for state in MANUSCRIPT_WORKFLOW.blockable_states}

_PROHIBITED_DETAIL_KEYS = (
    'exact_comment', 'original_comment', 'reviewer_comment',
    'manuscript_text', 'proposed_text', 'approved_text',
    'response_text', 'content', 'secret', 'token', 'password', 'api_key',
)


def _safe_details(details: dict[str, Any] | None) -> dict[str, str | int | bool | None]:
    result: dict[str, str | int | bool | None] = {}
    for key, value in (details or {}).items():
        normalized = str(key).casefold()
        if any(term in normalized for term in _PROHIBITED_DETAIL_KEYS):
            raise ValueError(f'audit detail key is not confidentiality-safe: {key}')
        if not isinstance(value, (str, int, bool, type(None))):
            raise ValueError(f'audit detail must be scalar: {key}')
        if isinstance(value, str) and len(value) > 500:
            raise ValueError(f'audit detail is too long: {key}')
        result[str(key)] = value
    return result


class ProjectStateService:
    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).expanduser().resolve()
        self.state_path = self.project_root / 'config' / 'project_state.json'
        self.timeline_path = self.project_root / 'audit' / 'project_timeline.jsonl'
        self.transaction_path = self.project_root / 'audit' / 'project_state.pending.json'
        self.lock_path = self.project_root / 'audit' / 'project_state.lock'
        self._thread_lock = threading.RLock()
        self._lock_depth = 0

    @contextmanager
    def _exclusive_lock(self, *, timeout: float = 5.0) -> Iterator[None]:
        """Serialize state/audit readers and writers across threads and processes."""
        if timeout < 0:
            raise ValueError('project state lock timeout cannot be negative')
        with self._thread_lock:
            if self._lock_depth:
                self._lock_depth += 1
                try:
                    yield
                finally:
                    self._lock_depth -= 1
                return

            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            self._validate_project_path(self.lock_path)
            flags = os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
            descriptor = os.open(self.lock_path, flags, 0o600)
            handle = os.fdopen(descriptor, 'r+b')
            locked = False
            try:
                self._validate_project_path(self.lock_path)
                if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                    raise ValueError('project state lock must be a regular file')
                if os.name == 'nt':
                    import msvcrt
                    handle.seek(0, os.SEEK_END)
                    if handle.tell() == 0:
                        handle.write(b'\0')
                        handle.flush()
                    handle.seek(0)
                else:
                    import fcntl

                deadline = time.monotonic() + timeout
                while True:
                    try:
                        if os.name == 'nt':
                            handle.seek(0)
                            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                        else:
                            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        locked = True
                        break
                    except OSError as exc:
                        contention = (
                            exc.errno in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}
                            or getattr(exc, 'winerror', None) in {33, 36}
                        )
                        if not contention:
                            raise
                        if time.monotonic() >= deadline:
                            raise TimeoutError('project state is busy; retry after the active operation completes') from exc
                        time.sleep(0.05)

                self._lock_depth = 1
                yield
            finally:
                self._lock_depth = 0
                try:
                    if locked:
                        if os.name == 'nt':
                            handle.seek(0)
                            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                        else:
                            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                finally:
                    handle.close()

    def _validate_project_path(self, path: Path) -> None:
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError('project state storage must not use symbolic links')
        try:
            parent = path.parent.resolve()
        except OSError as exc:
            raise ValueError('project state storage path is unavailable') from exc
        if not parent.is_relative_to(self.project_root):
            raise ValueError('project state storage escaped the project workspace')

    @staticmethod
    def _fsync_directory(directory: Path) -> None:
        if os.name != 'posix':
            return
        descriptor = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def _atomic_bytes(self, path: Path, payload: bytes, *, prefix: str) -> None:
        self._validate_project_path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._validate_project_path(path)
        descriptor, temporary = tempfile.mkstemp(
            prefix=prefix, suffix='.tmp', dir=path.parent,
        )
        try:
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            self._validate_project_path(path)
            os.replace(temporary, path)
            self._fsync_directory(path.parent)
        except Exception:
            Path(temporary).unlink(missing_ok=True)
            raise

    def _atomic_write(self, record: ProjectStateRecord) -> None:
        payload = json.dumps(
            record.model_dump(mode='json'), indent=2, sort_keys=True,
        ) + '\n'
        self._atomic_bytes(
            self.state_path, payload.encode('utf-8'), prefix='project-state-',
        )

    def _read_timeline(self) -> list[ProjectAuditEvent]:
        self._validate_project_path(self.timeline_path)
        if not self.timeline_path.exists():
            return []
        if not self.timeline_path.is_file():
            raise ValueError('project timeline is not a regular file')
        raw = self.timeline_path.read_bytes()
        if raw and not raw.endswith(b'\n'):
            raise ValueError('project timeline has an incomplete trailing event')
        try:
            text = raw.decode('utf-8')
            return [
                ProjectAuditEvent.model_validate_json(line)
                for line in text.splitlines() if line.strip()
            ]
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValueError('invalid project audit timeline; manual review required') from exc

    def _append(self, event: ProjectAuditEvent) -> None:
        events = self._read_timeline()
        if any(
            item.sequence != index or item.project_id != event.project_id
            for index, item in enumerate(events)
        ):
            raise ValueError('project timeline is not continuous; manual review required')
        if len(events) == event.sequence + 1 and events[-1] == event:
            return
        if len(events) != event.sequence:
            raise ValueError('project timeline sequence conflicts with the pending event')
        existing = self.timeline_path.read_bytes() if self.timeline_path.is_file() else b''
        if existing and not existing.endswith(b'\n'):
            raise ValueError('project timeline has an incomplete trailing event')
        line = json.dumps(event.model_dump(mode='json'), sort_keys=True).encode('utf-8') + b'\n'
        self._atomic_bytes(
            self.timeline_path, existing + line, prefix='project-timeline-',
        )

    def _write_transaction(
        self, previous: ProjectStateRecord | None,
        updated: ProjectStateRecord, event: ProjectAuditEvent, *, operation: str,
    ) -> None:
        if operation not in {'initialize', 'transition', 'block', 'record_event'}:
            raise ValueError('unknown project-state transaction operation')
        payload = {
            'schema_version': 2,
            'operation': operation,
            'previous_state': previous.model_dump(mode='json') if previous else None,
            'updated_state': updated.model_dump(mode='json'),
            'event': event.model_dump(mode='json'),
        }
        serialized = json.dumps(payload, indent=2, sort_keys=True) + '\n'
        self._atomic_bytes(
            self.transaction_path, serialized.encode('utf-8'),
            prefix='project-state-transaction-',
        )

    def _clear_transaction(self) -> None:
        self._validate_project_path(self.transaction_path)
        self.transaction_path.unlink(missing_ok=True)
        self._fsync_directory(self.transaction_path.parent)

    def _persist(
        self, previous: ProjectStateRecord | None,
        updated: ProjectStateRecord, event: ProjectAuditEvent, *, operation: str,
    ) -> None:
        with self._exclusive_lock():
            self._recover_pending()
            if self.transaction_path.exists():
                raise ValueError(
                    'pending project audit transaction requires domain-specific recovery; manual review required'
                )
            # Recheck the read snapshot while holding the cross-process lock.
            # Two callers may validate the same prior state before either writes.
            self._validate_project_path(self.state_path)
            if self.state_path.exists():
                if not self.state_path.is_file():
                    raise ValueError('project state is not a regular file; manual review required')
                current = ProjectStateRecord.model_validate_json(
                    self.state_path.read_text(encoding='utf-8')
                )
            else:
                current = None
            if current != previous:
                raise RuntimeError('project state changed during concurrent update; reload and retry')
            events = self._read_timeline()
            project_id = updated.project_id
            if any(item.sequence != index or item.project_id != project_id
                   for index, item in enumerate(events)):
                raise ValueError('project timeline is not continuous; manual review required')
            if previous is None:
                if events:
                    raise RuntimeError('project timeline changed during initialization; reload and retry')
            elif (
                len(events) != previous.sequence + 1
                or events[-1].to_state is not previous.state
                or events[-1].timestamp != previous.updated_at
            ):
                raise ValueError('project state and audit timeline are inconsistent; manual review required')
            if (
                updated.sequence != (previous.sequence + 1 if previous else 0)
                or event.sequence != updated.sequence
                or event.project_id != updated.project_id
                or event.timestamp != updated.updated_at
            ):
                raise ValueError('project state and audit event identity mismatch; manual review required')
            # The journal is durable before either side of the state/timeline pair moves.
            self._write_transaction(previous, updated, event, operation=operation)
            self._atomic_write(updated)
            self._append(event)
            published = self._read_timeline()
            if len(published) != event.sequence + 1 or published[-1] != event:
                raise ValueError(
                    'project audit event was not durably appended; pending transaction retained for recovery'
                )
            self._clear_transaction()

    def _recover_pending(self) -> None:
        with self._exclusive_lock():
            self._recover_pending_unlocked()

    def _recover_pending_unlocked(self) -> None:
        self._validate_project_path(self.transaction_path)
        if not self.transaction_path.exists():
            return
        try:
            payload = json.loads(self.transaction_path.read_text(encoding='utf-8'))
            if not isinstance(payload, dict):
                raise ValueError('unexpected transaction schema')
            schema_version = payload.get('schema_version')
            if schema_version == 1 and set(payload) == {
                'schema_version', 'previous_state', 'updated_state', 'event',
            }:
                operation = 'legacy'
            elif schema_version == 2 and set(payload) == {
                'schema_version', 'operation', 'previous_state', 'updated_state', 'event',
            }:
                operation = payload['operation']
                if operation not in {'initialize', 'transition', 'block', 'record_event'}:
                    raise ValueError('unexpected transaction operation')
            else:
                raise ValueError('unexpected transaction schema')
            previous = (
                ProjectStateRecord.model_validate(payload['previous_state'])
                if payload['previous_state'] is not None else None
            )
            updated = ProjectStateRecord.model_validate(payload['updated_state'])
            event = ProjectAuditEvent.model_validate(payload['event'])
        except (OSError, TypeError, ValueError) as exc:
            raise ValueError(
                'pending project-state transaction is invalid; manual review required'
            ) from exc

        try:
            safe_details = _safe_details(event.details)
        except ValueError as exc:
            raise ValueError(
                'pending audit details are not confidentiality-safe; manual review required'
            ) from exc
        if safe_details != event.details:
            raise ValueError(
                'pending audit details are not confidentiality-safe; manual review required'
            )
        if (
            event.project_id != updated.project_id
            or event.sequence != updated.sequence
            or event.to_state is not updated.state
            or event.timestamp != updated.updated_at
        ):
            raise ValueError('pending project-state transaction identity mismatch; manual review required')
        if previous is None:
            if (
                operation not in {'initialize', 'legacy'}
                or updated.sequence != 0 or event.sequence != 0
                or event.from_state is not None
                or event.event_type != 'PROJECT_STATE_INITIALIZED'
                or event.action != 'initialize'
            ):
                raise ValueError('pending initialization transaction is inconsistent; manual review required')
        elif (
            operation == 'initialize'
            or previous.project_id != updated.project_id
            or updated.sequence != previous.sequence + 1
            or event.from_state is not previous.state
        ):
            raise ValueError('pending project-state transition is inconsistent; manual review required')

        self._validate_project_path(self.state_path)
        if self.state_path.exists():
            if not self.state_path.is_file():
                raise ValueError('project state is not a regular file; manual review required')
            try:
                current = ProjectStateRecord.model_validate_json(
                    self.state_path.read_text(encoding='utf-8')
                )
            except (OSError, ValueError) as exc:
                raise ValueError(
                    'project state conflicts with pending transaction; manual review required'
                ) from exc
        else:
            current = None
        if current != previous and current != updated:
            raise ValueError('project state conflicts with pending transaction; manual review required')

        events = self._read_timeline()
        # A release transition is reconciled only by recover_release_transition,
        # which verifies the saved approval and preceding approval event.
        if operation == 'transition' and updated.state is ProjectState.RELEASED:
            if event in events and current != updated:
                raise ValueError(
                    'release state does not match its audit event; manual review required'
                )
            self._clear_transaction()
            return

        if any(
            item.sequence != index or item.project_id != updated.project_id
            for index, item in enumerate(events)
        ):
            raise ValueError('project timeline conflicts with pending transaction; manual review required')
        event_present = (
            len(events) == event.sequence + 1 and bool(events) and events[-1] == event
        )
        if len(events) not in {event.sequence, event.sequence + 1}:
            raise ValueError('project timeline sequence conflicts with pending transaction; manual review required')
        if len(events) == event.sequence + 1 and not event_present:
            raise ValueError('project timeline contains a different event at the pending sequence')
        prefix = events[:event.sequence]
        if len(prefix) != event.sequence:
            raise ValueError('project timeline prefix is incomplete; manual review required')
        if previous is None:
            if prefix:
                raise ValueError('initialization timeline is not empty; manual review required')
        elif (
            not prefix or prefix[-1].sequence != previous.sequence
            or prefix[-1].to_state is not previous.state
            or prefix[-1].timestamp != previous.updated_at
        ):
            raise ValueError('project timeline does not match prior state; manual review required')

        if event_present:
            if current != updated:
                raise ValueError(
                    'project state does not match its published audit event; manual review required'
                )
            self._clear_transaction()
            return

        if operation == 'legacy':
            raise ValueError('legacy pending transaction requires manual review')
        if current == updated:
            if operation == 'record_event':
                # Audit-only events may have domain-specific evidence/approval checks.
                # Keep the journal visible; the owning workflow must validate before repair.
                return
            if operation == 'initialize':
                self._validate_project_path(self.state_path)
                self.state_path.unlink(missing_ok=True)
                self._fsync_directory(self.state_path.parent)
            elif previous is not None:
                # A non-release transition/block rolls back to the last audited state.
                self._atomic_write(previous)
        self._clear_transaction()

    def initialize(self, project_id: str, *, actor: str = 'system') -> ProjectStateRecord:
        self._recover_pending()
        self._validate_project_path(self.state_path)
        if self.state_path.exists():
            raise FileExistsError(f'project state already exists: {self.state_path}')
        now = datetime.now(UTC)
        record = ProjectStateRecord(
            project_id=project_id, state=ProjectState.NEW,
            next_required_action=NEXT_ACTION[ProjectState.NEW],
            sequence=0, updated_at=now,
        )
        event = ProjectAuditEvent(
            sequence=0, timestamp=now, project_id=project_id,
            event_type='PROJECT_STATE_INITIALIZED', actor=actor,
            to_state=ProjectState.NEW, action='initialize',
        )
        self._persist(None, record, event, operation='initialize')
        return record

    def load(self) -> ProjectStateRecord:
        with self._exclusive_lock():
            self._recover_pending()
            self._validate_project_path(self.state_path)
            if not self.state_path.is_file():
                raise FileNotFoundError(f'project state is missing: {self.state_path}')
            try:
                return ProjectStateRecord.model_validate_json(
                    self.state_path.read_text(encoding='utf-8')
                )
            except (OSError, ValueError) as exc:
                raise ValueError(f'invalid project state: {self.state_path}') from exc

    def transition(
        self, target: ProjectState | str, *, action: str, actor: str,
        details: dict[str, Any] | None = None,
    ) -> ProjectStateRecord:
        current = self.load()
        destination = ProjectState(target)
        if current.state is ProjectState.BLOCKED and destination is not current.blocked_from:
            raise ValueError('a blocked project may resume only its recorded prior state')
        try:
            MANUSCRIPT_WORKFLOW.require_transition(
                current.state.value, destination.value,
                blocked_from=current.blocked_from.value if current.blocked_from else None,
            )
        except ValueError as exc:
            raise ValueError(
                f'invalid project transition: {current.state.value} -> {destination.value}'
            ) from exc
        now = datetime.now(UTC)
        updated = ProjectStateRecord.model_validate({
            **current.model_dump(),
            'state': destination, 'previous_state': current.state,
            'blocked_from': None, 'blockers': [],
            'next_required_action': NEXT_ACTION[destination],
            'sequence': current.sequence + 1, 'updated_at': now,
        })
        event = ProjectAuditEvent(
            sequence=updated.sequence, timestamp=now,
            project_id=current.project_id, event_type='STATE_TRANSITION',
            actor=actor, from_state=current.state, to_state=destination,
            action=action, details=_safe_details(details),
        )
        self._persist(current, updated, event, operation='transition')
        return updated

    def block(
        self, blockers: list[str], *, action: str, actor: str,
        details: dict[str, Any] | None = None,
    ) -> ProjectStateRecord:
        current = self.load()
        try:
            MANUSCRIPT_WORKFLOW.require_block(current.state.value)
        except ValueError as exc:
            raise ValueError(f'cannot block a project in {current.state.value}') from exc
        now = datetime.now(UTC)
        updated = ProjectStateRecord.model_validate({
            **current.model_dump(),
            'state': ProjectState.BLOCKED, 'previous_state': current.state,
            'blocked_from': current.state, 'blockers': blockers,
            'next_required_action': NEXT_ACTION[ProjectState.BLOCKED],
            'sequence': current.sequence + 1, 'updated_at': now,
        })
        event = ProjectAuditEvent(
            sequence=updated.sequence, timestamp=now,
            project_id=current.project_id, event_type='PROJECT_BLOCKED',
            actor=actor, from_state=current.state, to_state=ProjectState.BLOCKED,
            action=action, details=_safe_details(details),
        )
        self._persist(current, updated, event, operation='block')
        return updated

    def record_event(
        self, *, event_type: str, action: str, actor: str,
        details: dict[str, Any] | None = None,
    ) -> ProjectAuditEvent:
        current = self.load()
        now = datetime.now(UTC)
        updated = ProjectStateRecord.model_validate({
            **current.model_dump(),
            'sequence': current.sequence + 1, 'updated_at': now,
        })
        event = ProjectAuditEvent(
            sequence=updated.sequence, timestamp=now,
            project_id=current.project_id, event_type=event_type,
            actor=actor, from_state=current.state, to_state=current.state,
            action=action, details=_safe_details(details),
        )
        self._persist(current, updated, event, operation='record_event')
        return event

    def _recover_unsigned_visual_template_preparation(self, *, actor: str, template_sha256: str) -> None:
        """Append only a previously bound missing unsigned preparation event."""
        with self._exclusive_lock():
            self._recover_unsigned_visual_template_preparation_unlocked(actor=actor, template_sha256=template_sha256)

    def _recover_unsigned_visual_template_preparation_unlocked(self, *, actor: str, template_sha256: str) -> None:
        state = self.load()  # validates the pending state pair and timeline prefix
        if state.state is not ProjectState.VISUAL_QA or not self.transaction_path.is_file():
            raise ValueError('no pending unsigned visual template preparation')
        pending = json.loads(self.transaction_path.read_bytes())
        event = ProjectAuditEvent.model_validate(pending['event'])
        previous = (ProjectStateRecord.model_validate(pending['previous_state'])
                    if pending['previous_state'] is not None else None)
        if (
            pending['schema_version'] != 2 or pending['operation'] != 'record_event'
            or previous is None
            or previous != state.model_copy(update={'sequence': previous.sequence, 'updated_at': previous.updated_at})
            or event.from_state is not ProjectState.VISUAL_QA or event.to_state is not ProjectState.VISUAL_QA
            or event.event_type != 'VISUAL_QA_TEMPLATE_PREPARED' or event.action != 'prepare_visual_qa'
            or not actor or actor != event.actor
            or event.details != {'visual_template_sha256': template_sha256}
        ):
            raise ValueError('pending unsigned visual template evidence does not match; manual review required')
        self._append(event)
        self._clear_transaction()

    def recover_release_transition(
        self, *, actor: str, approval_details: dict[str, Any],
    ) -> ProjectStateRecord:
        '''Restore only the auditable transition already committed to project state.'''
        with self._exclusive_lock():
            return self._recover_release_transition_unlocked(actor=actor, approval_details=approval_details)

    def _recover_release_transition_unlocked(
        self, *, actor: str, approval_details: dict[str, Any],
    ) -> ProjectStateRecord:
        state = self.load()
        if state.state is not ProjectState.RELEASED or state.previous_state is not ProjectState.READY_FOR_RELEASE:
            raise ValueError('release transition recovery requires an exact persisted released state')
        timeline = self.timeline()
        if not timeline or any(
            event.sequence != index or event.project_id != state.project_id
            for index, event in enumerate(timeline)
        ):
            raise ValueError('release timeline is not continuous; manual review required')
        expected = ProjectAuditEvent(
            sequence=state.sequence, timestamp=state.updated_at, project_id=state.project_id,
            event_type='STATE_TRANSITION', actor=actor, from_state=ProjectState.READY_FOR_RELEASE,
            to_state=ProjectState.RELEASED, action='build_release_package',
            details=_safe_details({'release_name': approval_details['release_name']}),
        )
        already_recorded = timeline[-1] == expected
        prior = timeline[-2] if already_recorded and len(timeline) > 1 else timeline[-1]
        if (
            prior.sequence != state.sequence - 1
            or prior.event_type != 'FINAL_APPROVAL_RECORDED'
            or prior.action != 'final_release'
            or prior.actor != actor
            or prior.from_state is not ProjectState.READY_FOR_RELEASE
            or prior.to_state is not ProjectState.READY_FOR_RELEASE
            or prior.details != _safe_details(approval_details)
            or prior.timestamp > state.updated_at
        ):
            raise ValueError('release transition lacks its exact approval event; manual review required')
        if not already_recorded:
            self._append(expected)
        return state

    def timeline(self) -> list[ProjectAuditEvent]:
        with self._exclusive_lock():
            self._recover_pending()
            return self._read_timeline()
