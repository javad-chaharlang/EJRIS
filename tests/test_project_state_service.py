import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from scholarly_revision.models.project_state import ProjectState
from scholarly_revision.services.project_state_service import ProjectStateService


def test_state_transitions_block_resume_and_timeline(tmp_path: Path) -> None:
    root = tmp_path / 'project'
    (root / 'config').mkdir(parents=True)
    (root / 'audit').mkdir()
    service = ProjectStateService(root)
    record = service.initialize('synthetic-project', actor='tester')
    assert record.state is ProjectState.NEW
    record = service.transition(
        ProjectState.INTAKE_PENDING, action='begin', actor='tester',
    )
    assert record.state is ProjectState.INTAKE_PENDING
    with pytest.raises(ValueError, match='invalid project transition'):
        service.transition(ProjectState.RELEASED, action='skip', actor='tester')
    blocked = service.block(
        ['Synthetic missing input'], action='check', actor='tester',
    )
    assert blocked.blocked_from is ProjectState.INTAKE_PENDING
    resumed = service.transition(
        ProjectState.INTAKE_PENDING, action='resume', actor='tester',
    )
    assert resumed.state is ProjectState.INTAKE_PENDING
    timeline = service.timeline()
    assert [item.sequence for item in timeline] == list(range(len(timeline)))
    assert timeline[-1].to_state is ProjectState.INTAKE_PENDING


def test_audit_details_reject_confidential_content_keys(tmp_path: Path) -> None:
    root = tmp_path / 'project'
    (root / 'config').mkdir(parents=True)
    (root / 'audit').mkdir()
    service = ProjectStateService(root)
    service.initialize('synthetic-project')
    with pytest.raises(ValueError, match='confidentiality-safe'):
        service.record_event(
            event_type='BAD', action='bad', actor='tester',
            details={'manuscript_text': 'not written'},
        )


@pytest.mark.parametrize('operation', ['transition', 'block', 'record_event', 'empty_blockers'])
def test_invalid_operation_preserves_state_and_timeline(tmp_path: Path, operation: str) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    before = service.state_path.read_bytes(), service.timeline_path.read_bytes()
    kwargs = dict(action='test', actor='tester', details={'manuscript_text': 'synthetic'})
    with pytest.raises(ValueError):
        if operation == 'transition':
            service.transition(ProjectState.INTAKE_PENDING, **kwargs)
        elif operation == 'block':
            service.block(['Synthetic blocker'], **kwargs)
        elif operation == 'empty_blockers':
            service.block([], action='test', actor='tester')
        else:
            service.record_event(event_type='TEST', **kwargs)
    assert (service.state_path.read_bytes(), service.timeline_path.read_bytes()) == before
    service.transition(ProjectState.INTAKE_PENDING, action='retry', actor='tester')
    assert service.load().sequence == 1
    assert [event.sequence for event in service.timeline()] == [0, 1]


def test_invalid_initialization_can_be_retried(tmp_path: Path) -> None:
    service = ProjectStateService(tmp_path)
    with pytest.raises(ValueError):
        service.initialize('synthetic-project', actor='')
    assert not service.state_path.exists()
    assert not service.timeline_path.exists()
    assert service.initialize('synthetic-project').sequence == 0
    assert len(service.timeline()) == 1


def test_blocked_new_project_can_resume_only_new(tmp_path):
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    service.block(['Synthetic intake obstacle'], action='check', actor='tester')
    before = service.state_path.read_bytes(), service.timeline_path.read_bytes()
    with pytest.raises(ValueError, match='recorded prior state'):
        service.transition(ProjectState.INTAKE_PENDING, action='skip', actor='tester')
    assert (service.state_path.read_bytes(), service.timeline_path.read_bytes()) == before
    assert service.transition(ProjectState.NEW, action='resume', actor='tester').state is ProjectState.NEW
    assert service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester').sequence == 3


def test_direct_block_transition_does_not_bypass_required_blocker(tmp_path):
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester')
    before = service.state_path.read_bytes(), service.timeline_path.read_bytes()
    with pytest.raises(ValueError, match='invalid project transition'):
        service.transition(ProjectState.BLOCKED, action='skip blocker', actor='tester')
    assert (service.state_path.read_bytes(), service.timeline_path.read_bytes()) == before


@pytest.mark.parametrize('operation', ['transition', 'block'])
def test_interrupted_timeline_publication_rolls_back_to_last_audited_state(
        tmp_path: Path, monkeypatch, operation: str) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    original = service._atomic_bytes

    def fail_timeline(path, payload, *, prefix):
        if path == service.timeline_path:
            raise OSError('injected synthetic timeline publication failure')
        original(path, payload, prefix=prefix)

    monkeypatch.setattr(service, '_atomic_bytes', fail_timeline)
    with pytest.raises(OSError, match='injected synthetic timeline'):
        if operation == 'transition':
            service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester')
        elif operation == 'block':
            service.block(['Synthetic blocker'], action='check', actor='tester')

    assert service.transaction_path.is_file()
    recovered_service = ProjectStateService(tmp_path)
    recovered = recovered_service.load()
    timeline = recovered_service.timeline()
    assert not service.transaction_path.exists()
    assert recovered.state is ProjectState.NEW
    assert recovered.sequence == 0
    assert [event.sequence for event in timeline] == [0]
    assert timeline[0].event_type == 'PROJECT_STATE_INITIALIZED'

def test_interrupted_state_publication_keeps_last_audited_state(
        tmp_path: Path, monkeypatch) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')

    def fail_state(_record):
        raise OSError('injected synthetic state publication failure')

    monkeypatch.setattr(service, '_atomic_write', fail_state)
    with pytest.raises(OSError, match='injected synthetic state'):
        service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester')
    assert service.transaction_path.is_file()

    recovered_service = ProjectStateService(tmp_path)
    recovered = recovered_service.load()
    assert recovered.state is ProjectState.NEW
    assert recovered.sequence == 0
    assert [event.sequence for event in recovered_service.timeline()] == [0]
    assert not service.transaction_path.exists()

def test_interrupted_initialization_can_be_retried_after_reconciliation(
        tmp_path: Path, monkeypatch) -> None:
    service = ProjectStateService(tmp_path)

    def fail_state(_record):
        raise OSError('injected synthetic initial state publication failure')

    monkeypatch.setattr(service, '_atomic_write', fail_state)
    with pytest.raises(OSError, match='injected synthetic initial state'):
        service.initialize('synthetic-project')
    assert service.transaction_path.is_file()

    recovered_service = ProjectStateService(tmp_path)
    record = recovered_service.initialize('synthetic-project')
    assert record.state is ProjectState.NEW
    assert [event.sequence for event in recovered_service.timeline()] == [0]
    assert not service.transaction_path.exists()

def test_recovery_does_not_overwrite_state_changed_outside_pending_transaction(
        tmp_path: Path, monkeypatch) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    original = service._atomic_bytes

    def fail_timeline(path, payload, *, prefix):
        if path == service.timeline_path:
            raise OSError('injected synthetic timeline publication failure')
        original(path, payload, prefix=prefix)

    monkeypatch.setattr(service, '_atomic_bytes', fail_timeline)
    with pytest.raises(OSError, match='injected synthetic timeline'):
        service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester')
    pending = service.transaction_path.read_bytes()
    service.state_path.write_text('{}', encoding='utf-8')

    with pytest.raises(ValueError, match='manual review required'):
        ProjectStateService(tmp_path).load()
    assert service.state_path.read_text(encoding='utf-8') == '{}'
    assert service.transaction_path.read_bytes() == pending


def test_recovery_does_not_duplicate_timeline_event_after_publish(
        tmp_path: Path, monkeypatch) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    original = service._fsync_directory
    audit_syncs = 0

    def fail_after_timeline_replace(directory):
        nonlocal audit_syncs
        if directory == service.timeline_path.parent:
            audit_syncs += 1
            if audit_syncs == 2:
                raise OSError('injected synthetic directory sync failure')
        original(directory)

    monkeypatch.setattr(service, '_fsync_directory', fail_after_timeline_replace)
    with pytest.raises(OSError, match='injected synthetic directory sync'):
        service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester')
    assert service.transaction_path.is_file()

    recovered_service = ProjectStateService(tmp_path)
    assert recovered_service.load().state is ProjectState.INTAKE_PENDING
    events = recovered_service.timeline()
    assert [event.sequence for event in events] == [0, 1]
    assert events[-1].action == 'begin'
    assert not service.transaction_path.exists()


def test_pending_transaction_rejects_confidential_audit_details(
        tmp_path: Path, monkeypatch) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    original = service._atomic_bytes

    def fail_timeline(path, payload, *, prefix):
        if path == service.timeline_path:
            raise OSError('injected synthetic timeline publication failure')
        original(path, payload, prefix=prefix)

    monkeypatch.setattr(service, '_atomic_bytes', fail_timeline)
    with pytest.raises(OSError, match='injected synthetic timeline'):
        service.transition(
            ProjectState.INTAKE_PENDING, action='begin', actor='tester',
            details={'step': 'synthetic'},
        )
    payload = json.loads(service.transaction_path.read_text(encoding='utf-8'))
    payload['event']['details'] = {'original_comment': 'private synthetic content'}
    service.transaction_path.write_text(json.dumps(payload), encoding='utf-8')
    pending = service.transaction_path.read_bytes()

    with pytest.raises(ValueError, match='manual review required'):
        ProjectStateService(tmp_path).load()
    assert service.transaction_path.read_bytes() == pending
    assert [json.loads(line)['sequence'] for line in service.timeline_path.read_text(encoding='utf-8').splitlines() if line] == [0]


def test_interrupted_record_event_remains_pending_for_domain_specific_recovery(
        tmp_path: Path, monkeypatch) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    original = service._atomic_bytes

    def fail_timeline(path, payload, *, prefix):
        if path == service.timeline_path:
            raise OSError('injected synthetic timeline publication failure')
        original(path, payload, prefix=prefix)

    monkeypatch.setattr(service, '_atomic_bytes', fail_timeline)
    with pytest.raises(OSError, match='injected synthetic timeline'):
        service.record_event(
            event_type='SYNTHETIC_EVENT', action='record', actor='tester',
        )

    recovered_service = ProjectStateService(tmp_path)
    assert [event.sequence for event in recovered_service.timeline()] == [0]
    assert recovered_service.load().sequence == 1
    assert service.transaction_path.is_file()
    with pytest.raises(ValueError, match='domain-specific recovery'):
        recovered_service.record_event(
            event_type='ANOTHER_EVENT', action='retry', actor='tester',
        )
    assert [event.sequence for event in recovered_service.timeline()] == [0]
    assert service.transaction_path.is_file()


def test_project_state_lock_excludes_another_process(tmp_path: Path) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')
    ready = tmp_path / 'lock-ready'
    release = tmp_path / 'lock-release'
    child = """
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'src'))
from scholarly_revision.services.project_state_service import ProjectStateService
service = ProjectStateService(sys.argv[1])
with service._exclusive_lock(timeout=5):
    Path(sys.argv[2]).write_text('ready', encoding='utf-8')
    deadline = time.monotonic() + 5
    while not Path(sys.argv[3]).exists():
        if time.monotonic() >= deadline:
            raise TimeoutError('parent did not release project-state lock')
        time.sleep(0.02)
"""
    process = subprocess.Popen(
        [sys.executable, '-c', child, str(tmp_path), str(ready), str(release)],
        cwd=Path.cwd(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        deadline = time.monotonic() + 5
        while not ready.is_file() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)
        if not ready.is_file():
            pytest.fail(f'child process did not acquire the state lock: {process.poll()}')
        contender = ProjectStateService(tmp_path)
        with pytest.raises(TimeoutError, match='project state is busy'):
            with contender._exclusive_lock(timeout=0.15):
                pytest.fail('second process entered a held project-state lock')
    finally:
        release.write_text('release', encoding='utf-8')
        try:
            stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate(timeout=5)
            pytest.fail(f'child lock process did not exit: {stderr}')
    assert process.returncode == 0, stderr
    assert service.transition(
        ProjectState.INTAKE_PENDING, action='after_lock', actor='tester',
    ).sequence == 1


def test_concurrent_transitions_reject_stale_state_snapshot(tmp_path: Path) -> None:
    root = tmp_path / 'project'
    first = ProjectStateService(root)
    second = ProjectStateService(root)
    first.initialize('synthetic-project')
    barrier = threading.Barrier(2)
    for service in (first, second):
        original = service._persist

        def synchronized_persist(*args, _original=original, **kwargs):
            barrier.wait(timeout=3)
            return _original(*args, **kwargs)

        service._persist = synchronized_persist

    outcomes: list[str] = []

    def advance(service: ProjectStateService) -> None:
        try:
            service.transition(
                ProjectState.INTAKE_PENDING, action='concurrent', actor='tester',
            )
            outcomes.append('committed')
        except RuntimeError as exc:
            outcomes.append(str(exc))

    threads = [
        threading.Thread(target=advance, args=(first,)),
        threading.Thread(target=advance, args=(second,)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)
    assert all(not thread.is_alive() for thread in threads)
    assert outcomes.count('committed') == 1
    assert outcomes.count('project state changed during concurrent update; reload and retry') == 1
    assert first.load().sequence == 1
    assert [event.sequence for event in first.timeline()] == [0, 1]


@pytest.mark.parametrize('published', [False, True])
def test_pending_transition_keeps_evidence_when_prior_audit_time_differs(
        tmp_path: Path, monkeypatch, published: bool) -> None:
    service = ProjectStateService(tmp_path)
    service.initialize('synthetic-project')

    def interrupt(*args, **kwargs):
        raise OSError('synthetic interruption')

    # Leave the journal behind both immediately before and immediately after
    # the new event becomes durable.
    monkeypatch.setattr(service, '_clear_transaction' if published else '_append', interrupt)
    with pytest.raises(OSError, match='synthetic interruption'):
        service.transition(ProjectState.INTAKE_PENDING, action='begin', actor='tester')
    assert service.transaction_path.is_file()
    events = [json.loads(line) for line in service.timeline_path.read_text(encoding='utf-8').splitlines()]
    assert len(events) == (2 if published else 1)
    events[0]['timestamp'] = '2000-01-01T00:00:00Z'  # independent synthetic audit inconsistency
    service.timeline_path.write_text(
        ''.join(json.dumps(event) + '\n' for event in events), encoding='utf-8',
    )
    paths = service.state_path, service.timeline_path, service.transaction_path
    before = tuple(path.read_bytes() for path in paths)

    with pytest.raises(ValueError, match='timeline does not match prior state'):
        ProjectStateService(tmp_path).load()
    assert tuple(path.read_bytes() for path in paths) == before
