"""Synthetic W10 preparation recovery; no visual inspection or release is approved."""
from hashlib import sha256
from pathlib import Path
import runpy

import pytest

from scholarly_revision.models.project_state import ProjectState
from scholarly_revision.services.gap_analysis_service import read_json, write_json
from scholarly_revision.services.orchestrator_service import OrchestratorService
from scholarly_revision.services.project_state_service import ProjectStateService


@pytest.mark.parametrize('interrupt_recovery_after_append', [False, True])
def test_response_only_unsigned_visual_preparation_recovery(tmp_path, monkeypatch, interrupt_recovery_after_append):
    fixture = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'scripts/smoke_installed_wheel.py'))
    prepare = OrchestratorService.prepare_visual_qa
    append = ProjectStateService._append

    def prepare_with_interruption(service, project, *, actor):
        states = ProjectStateService(project)
        before_timeline = states.timeline_path.read_bytes()

        def crash_on_prepare(self, event):
            if event.event_type == 'VISUAL_QA_TEMPLATE_PREPARED':
                raise OSError('synthetic interruption before W10 preparation audit')
            return append(self, event)

        with monkeypatch.context() as broken:
            broken.setattr(ProjectStateService, '_append', crash_on_prepare)
            with pytest.raises(OSError, match='synthetic interruption'):
                prepare(service, project, actor=actor)
        template = project / 'working' / 'manual_visual_qa_decision_template.json'
        original = template.read_bytes()
        marker = states.transaction_path.read_bytes()
        pending = read_json(states.transaction_path)
        assert pending['event']['details'] == {'visual_template_sha256': sha256(original).hexdigest()}
        assert states.timeline_path.read_bytes() == before_timeline
        assert states.load().state is ProjectState.VISUAL_QA

        def hashes():
            return {p.relative_to(project): sha256(p.read_bytes()).hexdigest()
                    for p in project.rglob('*') if p.is_file()}
        def assert_denied(expected, *, by=actor):
            before = hashes()
            with pytest.raises(ValueError, match=expected):
                OrchestratorService(project.parent).recover_unsigned_visual_template_preparation(project, actor=by)
            assert hashes() == before

        assert_denied('evidence does not match', by='different synthetic preparer')
        pending['event']['details'] = {}
        write_json(states.transaction_path, pending)
        assert_denied('evidence does not match')  # unbound historical journal
        states.transaction_path.write_bytes(marker)
        pending = read_json(states.transaction_path)
        pending['event']['event_type'] = 'SYNTHETIC_UNRELATED_AUDIT'
        write_json(states.transaction_path, pending)
        assert_denied('evidence does not match')
        states.transaction_path.write_bytes(marker)

        template.write_bytes(original + b'\n')
        assert_denied('evidence does not match')  # semantic equality is insufficient
        template.write_bytes(original)
        signed = read_json(template)
        signed['decisions'][0]['decision_maker'] = 'SYNTHETIC INVALID FIELD'
        write_json(template, signed)
        assert_denied('does not match the five current artifacts')
        template.write_bytes(original)

        qa = project / 'outputs' / 'Scientific_QA_Report.xlsx'
        qa_bytes = qa.read_bytes()
        qa.write_bytes(qa_bytes + b'synthetic drift')
        assert_denied('does not match the five current artifacts')
        mutated = read_json(template)
        for row in mutated['decisions']:
            if row['artifact_name'] == qa.name:
                row['artifact_sha256'] = sha256(qa.read_bytes()).hexdigest()
        write_json(template, mutated)
        assert_denied('evidence does not match')  # coordinated no-edit workbook and template rewrite
        qa.write_bytes(qa_bytes)
        template.write_bytes(original)

        before = hashes()
        recovering = OrchestratorService(project.parent)
        if interrupt_recovery_after_append:
            def stop_before_clear(self):
                raise OSError('synthetic interruption after preparation append')
            with monkeypatch.context() as broken:
                broken.setattr(ProjectStateService, '_clear_transaction', stop_before_clear)
                with pytest.raises(OSError, match='interruption after'):
                    recovering.recover_unsigned_visual_template_preparation(project, actor=actor)
            assert states.transaction_path.read_bytes() == marker
            recovered = OrchestratorService(project.parent)
            with pytest.raises(ValueError, match='no pending'):
                recovered.recover_unsigned_visual_template_preparation(project, actor=actor)
        else:
            assert recovering.recover_unsigned_visual_template_preparation(project, actor=actor) == template
        after = hashes()
        assert set(before) - set(after) == {states.transaction_path.relative_to(project)}
        assert set(after) - set(before) == set()
        assert {k for k in after if after[k] != before[k]} == {states.timeline_path.relative_to(project)}
        assert len([e for e in states.timeline() if e.event_type == 'VISUAL_QA_TEMPLATE_PREPARED']) == 1
        assert states.load().state is ProjectState.VISUAL_QA
        assert_denied('no pending')
        return template  # remainder of smoke checks unsigned hashes and directly refuses W12

    monkeypatch.setattr(OrchestratorService, 'prepare_visual_qa', prepare_with_interruption)
    fixture['smoke_response_only_handoff'](tmp_path)
