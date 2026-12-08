'''Build immutable allowlisted local submission packages with SHA-256 hashes.'''

from __future__ import annotations

import shutil
from hashlib import sha256
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from scholarly_revision.models.release import (
    FinalReleaseReport, ReleaseArtifact, ReleaseManifest,
)
from scholarly_revision.models.scientific_audit import FinalReleaseReadiness
from scholarly_revision.services.final_release_service import current_final_release_approval
from scholarly_revision.services.gap_analysis_service import write_json
from scholarly_revision.services.project_workspace import sha256_file


@dataclass(frozen=True, slots=True)
class ReleasePackageResult:
    package_path: Path
    manifest_path: Path
    manifest: ReleaseManifest


_BASE_ARTIFACTS = (
    ('highlighted_manuscript', 'Revised_Manuscript_Highlighted.docx', 'Revised_Manuscript_Highlighted.docx'),
    ('clean_manuscript', 'Revised_Manuscript_Clean.docx', 'Revised_Manuscript_Clean.docx'),
    ('response_letter', 'Response_to_Reviewers.docx', 'Response_to_Reviewers.docx'),
    ('revision_workbook', 'Revision_Master.xlsx', 'Revision_Master.xlsx'),
    ('final_release_report', 'Final_Release_Report.json', 'Final_Release_Report.json'),
)


def build_release_package(
    project_root: str | Path,
    release_name: str,
) -> ReleasePackageResult:
    root = Path(project_root).expanduser().resolve()
    report_path = root / 'outputs' / 'Final_Release_Report.json'
    report_bytes = report_path.read_bytes()
    report = FinalReleaseReport.model_validate_json(report_bytes)
    allowed = report.readiness is FinalReleaseReadiness.READY or (
        report.readiness is FinalReleaseReadiness.READY_WITH_WARNINGS
        and report.final_author_approved
    )
    if not allowed or not report.release_permitted:
        raise ValueError(
            'release package requires READY or explicitly author-approved READY_WITH_WARNINGS'
        )
    approval, approved = current_final_release_approval(root)
    if not approved:
        raise ValueError('release package requires fresh artifact-bound author approval')
    approved_hashes = approval['artifact_sha256']
    if approved_hashes != report.approved_artifact_sha256:
        raise ValueError('release report is stale; rerun final consistency checks')
    report_hash = sha256(report_bytes).hexdigest()
    ReleaseManifest(
        release_name=release_name, created_at=datetime.now(UTC),
        readiness=report.readiness,
        final_author_approved=report.final_author_approved,
    )
    destination = root / 'Submission_Package' / release_name
    if destination.exists():
        raise FileExistsError(f'release package already exists: {destination}')
    outputs = root / 'outputs'
    candidates = [
        (role, outputs / source_name, release_file)
        for role, source_name, release_file in _BASE_ARTIFACTS
    ]
    candidates.append((
        'final_qa_report', outputs / 'Scientific_QA_Report.xlsx', 'Final_QA_Report.xlsx',
    ))
    missing = [path.name for _, path, _ in candidates if not path.is_file()]
    if missing:
        raise FileNotFoundError('release artifacts are missing: ' + ', '.join(missing))

    destination.mkdir(parents=True)
    artifacts = []
    try:
        for role, source, release_file in candidates:
            target = destination / release_file
            shutil.copy2(source, target)
            digest = sha256_file(target)
            expected = report_hash if role == 'final_release_report' else approved_hashes[source.name]
            if digest != expected:
                raise ValueError(f'release artifact changed during copy: {source.name}')
            artifacts.append(ReleaseArtifact(
                role=role,
                source_path=source.relative_to(root).as_posix(),
                release_path=target.relative_to(destination).as_posix(),
                sha256=digest,
                size_bytes=target.stat().st_size,
            ))
        manifest = ReleaseManifest(
            release_name=release_name,
            created_at=datetime.now(UTC),
            readiness=report.readiness,
            final_author_approved=report.final_author_approved,
            artifacts=artifacts,
            excluded_categories=[
                'original reviewer files', 'original manuscript',
                'confidential experimental files', 'API keys', 'local databases',
                'internal prompts', 'temporary files', 'synthetic fixtures',
            ],
        )
        manifest_path = write_json(
            destination / 'Release_Manifest.json',
            manifest.model_dump(mode='json'),
        )
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return ReleasePackageResult(
        package_path=destination,
        manifest_path=manifest_path,
        manifest=manifest,
    )
