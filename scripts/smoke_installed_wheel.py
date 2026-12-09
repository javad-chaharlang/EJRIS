"""Offline smoke of documented install artifacts; no checkout, AI, or real inputs."""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sysconfig
import time
import sys
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from docx import Document

import scholarly_revision
from scholarly_revision.models.project_state import ProjectState
from scholarly_revision.services.orchestrator_service import NewProjectRequest, OrchestratorService
from scholarly_revision.services.project_state_service import ProjectStateService


def stop_smoke_studio(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if os.name == 'nt':
        # Clean up only the exact tree the smoke opened. Windows terminate()
        # targets the shim alone and can orphan its Streamlit child.
        taskkill = Path(os.environ['SystemRoot']) / 'System32' / 'taskkill.exe'
        result = subprocess.run(
            [str(taskkill), '/PID', str(proc.pid), '/T', '/F'],
            capture_output=True, text=True, timeout=10, check=False,
        )
        if result.returncode != 0 and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
            raise AssertionError('Windows smoke process tree could not be stopped')
        proc.wait(timeout=10)
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def smoke_studio(workspace: Path, *, browser: bool) -> None:
    command = shutil.which('ejris-studio', path=sysconfig.get_path('scripts'))
    assert command, 'installed ejris-studio console entrypoint is missing'
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1', 0))
        port = reserved.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    log = workspace.parent / 'studio.log'
    with log.open('w', encoding='utf-8') as output:
        proc = subprocess.Popen([command, '--headless', '--port', str(port)],
                                cwd=workspace.parent, stdout=output,
                                stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise AssertionError(log.read_text(encoding='utf-8'))
                try:
                    with urlopen(url + '/_stcore/health', timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.25)
            else:
                raise AssertionError('installed Studio did not start: ' + log.read_text(encoding='utf-8'))
            assert f'Local URL: http://localhost:{port}' in log.read_text(encoding='utf-8')
            if browser:
                smoke_browser(url, workspace, port)
        finally:
            stop_smoke_studio(proc)
        for _ in range(20):
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=0.3):
                    pass
            except OSError:
                break
            time.sleep(0.10)
        else:
            raise AssertionError('installed Studio kept listening after stop')


def smoke_browser(url: str, workspace: Path, port: int) -> None:
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as pw:
        chromium = pw.chromium.launch(headless=True)
        try:
            page = chromium.new_page()
            # Keep the anonymous rehearsal on loopback only.
            page.route('**/*', lambda route: (
                route.continue_() if route.request.url.startswith(f'http://127.0.0.1:{port}/')
                else route.abort()
            ))
            page.goto(url)
            field = page.get_by_test_id('stSidebar').get_by_role('textbox', name='Workspace root')
            field.fill(str(workspace), timeout=30000)
            field.press('Tab')
            expect(page.get_by_text('Anonymous fixture', exact=True).first).to_be_visible(timeout=30000)
            expect(page.get_by_test_id('stException')).to_have_count(0)
        finally:
            chromium.close()


def smoke_agent(project: Path) -> None:
    from hashlib import sha256
    from unittest.mock import patch

    from ejris.core import MockProvider
    from scholarly_revision.models.agent_run import AgentRunStatus
    from scholarly_revision.models.agent_task import AgentTaskType, TransmissionDecision
    from scholarly_revision.services.agent_task_service import AgentTaskService
    from scholarly_revision.services.agent_worker_service import AgentWorkerService
    from scholarly_revision.tools.prompt_package_builder import PROMPT_VERSION

    package_data = files('scholarly_revision').joinpath('agent_prompts')
    names = {path.name for path in package_data.iterdir() if path.is_file()}
    assert names == {f'{kind.value.lower()}-v{PROMPT_VERSION}.txt' for kind in AgentTaskType}
    service = AgentTaskService(project)
    actor = 'Synthetic Author'

    def queued(purpose, kind=AgentTaskType.GENERAL_RESEARCH_NOTE):
        task = service.create_task(task_type=kind,
                                   purpose=purpose, created_by=actor)
        service.prepare_context(task.task_id)
        service.transmission_decision(
            task.task_id, TransmissionDecision.APPROVE_TRANSMISSION, actor=actor,
        )
        return task, service.queue(task.task_id, actor=actor)

    task, run = queued('Anonymous wheel verification')
    output = {'notes': [{
        'record_id': 'SYN-WHEEL-NOTE', 'related_comment_ids': [],
        'analysis': 'No real evidence was supplied.', 'evidence_ids': [],
        'uncertainties': ['Synthetic test only.'],
    }]}
    provider = MockProvider(json.dumps(output))
    with patch('scholarly_revision.services.agent_worker_service.detect_codex_capabilities',
               side_effect=AssertionError('offline smoke must never discover Codex')):
        assert AgentWorkerService(project, provider=provider).run(task.task_id) == 0
    run_dir = service.registry.run_dir(run.run_id)
    receipt = json.loads((run_dir / 'provider_receipt.json').read_text(encoding='utf-8'))
    assert receipt['synthetic'] is True and receipt['external'] is False
    assert receipt['prompt_sha256'] == sha256((run_dir / 'prompt.txt').read_bytes()).hexdigest()
    saved = service.registry.load_run(run.run_id)
    assert provider.calls == 1 and saved.validation_passed is True
    assert saved.status is AgentRunStatus.AUTHOR_REVIEW and saved.author_decision is None

    invalid_task, invalid_run = queued(
        'Anonymous fail-closed worker verification', AgentTaskType.REFERENCE_NEED_ANALYSIS,
    )
    invalid_dir = service.registry.run_dir(invalid_run.run_id)
    with (invalid_dir / 'prompt.txt').open('a', encoding='utf-8') as stream:
        stream.write('Unapproved synthetic change.')
    # Launch the actual packaged background process with no provider on PATH.
    with patch.dict(os.environ, {'PATH': ''}):
        process_id = AgentWorkerService(project).start_background(invalid_task.task_id)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        saved = service.registry.load_run(invalid_run.run_id)
        if saved.status is AgentRunStatus.FAILED:
            break
        time.sleep(0.10)
    else:
        raise AssertionError(f'packaged worker {process_id} did not fail closed')
    assert saved.failure_code == 'SOURCE_HASH_MISMATCH'
    assert not (invalid_dir / 'provider_receipt.json').exists()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true', help='Also inspect the installed dashboard with Chromium.')
    args = parser.parse_args()
    packaged = Path(scholarly_revision.__file__).resolve()
    assert packaged.is_relative_to(Path(sys.prefix).resolve()), packaged
    for name in ('skill_manifest.json', 'domain_packs.json'):
        assert files('scholarly_revision').joinpath(name).is_file(), name
    with TemporaryDirectory(prefix='ejris-wheel-smoke-') as temporary:
        root = Path(temporary)
        manuscript = root / 'anonymous.docx'
        doc = Document()
        doc.add_heading('Anonymous fixture', level=1)
        doc.add_paragraph('We discuss an adaptive method. No new results are asserted.')
        doc.save(manuscript)
        review = root / 'review.docx'
        doc = Document()
        doc.add_heading('Reviewer 1', level=1)
        doc.add_paragraph('Please clarify the terminology in the anonymous fixture.')
        doc.save(review)
        workspace = root / 'workspace'
        service = OrchestratorService(workspace)
        created = service.create_project(
            NewProjectRequest(
                workspace_root=workspace, project_name='Wheel Smoke', manuscript_id='SYN-WHEEL',
                manuscript_title='Anonymous fixture', journal='Synthetic Journal',
                revision_round=1, reviewer_count=1, manuscript_language='English',
                response_language='English', citation_style='numeric',
                result_status='NOT_APPLICABLE', reviewer_file=review, manuscript_file=manuscript,
            ),
            actor='Synthetic Author',
        )
        project = Path(service.registry.get(created.project_id).project_root)
        states = ProjectStateService(project)
        if created.state is ProjectState.INTAKE_REVIEW:
            service.complete_intake_review(project, actor='Synthetic Author')
        # Stage only the intervening phase states. This proves installed intake/QA,
        # not end-to-end author approval, manuscript mutation, or final release.
        for stage in (
            ProjectState.PLAN_APPROVAL, ProjectState.REVISION_DRAFTING,
            ProjectState.TEXT_APPROVAL, ProjectState.REVISION_APPLICATION,
            ProjectState.SCIENTIFIC_QA,
        ):
            states.transition(stage, action='wheel_smoke_fixture', actor='Synthetic Author')
        for name in ('Revised_Manuscript_Highlighted.docx', 'Revised_Manuscript_Clean.docx'):
            shutil.copyfile(manuscript, project / 'outputs' / name)
        result = service.run_scientific_qa(project, actor='Synthetic Author')
        assert (project / 'audit' / 'scientific_qa_report.json').is_file()
        assert (project / 'outputs' / 'Scientific_QA_Report.xlsx').is_file()
        assert any(
            issue.category == 'TERMINOLOGY' and any('adaptive method' in evidence for evidence in issue.evidence)
            for issue in result.report.issues
        )
        smoke_agent(project)
        smoke_studio(workspace, browser=args.browser)
    print('Installed EJRIS wheel: local synthetic intake, configured QA, governed offline agent checks, and Studio launch/stop passed.')


if __name__ == '__main__':
    main()
