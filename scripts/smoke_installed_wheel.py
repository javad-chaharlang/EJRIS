"""Offline smoke of documented install artifacts; no checkout, AI, or real inputs."""
import shutil
import sys
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document

import scholarly_revision
from scholarly_revision.models.project_state import ProjectState
from scholarly_revision.services.orchestrator_service import NewProjectRequest, OrchestratorService
from scholarly_revision.services.project_state_service import ProjectStateService


def main():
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
    print('Installed EJRIS wheel: local synthetic intake and configured scientific QA passed.')


if __name__ == '__main__':
    main()
