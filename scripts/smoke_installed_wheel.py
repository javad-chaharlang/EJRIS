"""Offline smoke of documented install artifacts; no checkout, AI, or real inputs."""
import argparse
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
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        if os.name == 'posix':
            try:
                with urlopen(url + '/_stcore/health', timeout=1):
                    raise AssertionError('installed Studio kept listening after stop')
            except OSError:
                pass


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
        smoke_studio(workspace, browser=args.browser)
    print('Installed EJRIS wheel: local synthetic intake, configured QA, and Studio launch/stop passed.')


if __name__ == '__main__':
    main()
