from __future__ import annotations
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import streamlit as st
from scholarly_revision.models.agent_context import ContextPolicy
from scholarly_revision.models.agent_task import AgentTaskType
from scholarly_revision.ui.agent_controls import render_agent_task_launcher
from scholarly_revision.ui.components.studio import download, empty_state, kpis, load_json, page_header, state_banner
from scholarly_revision.ui.state import redact_exception, save_uploaded_file
from scholarly_revision.services.project_workspace import sha256_file


def manuscript_report_current(root: Path, report: dict) -> bool:
    expected = report.get('source_hashes', {})
    try:
        return all(expected.get(key) and sha256_file(root / 'outputs' / filename) == expected[key]
                   for key, filename in (
                       ('highlighted_manuscript', 'Revised_Manuscript_Highlighted.docx'),
                       ('clean_manuscript', 'Revised_Manuscript_Clean.docx'),
                   ))
    except (OSError, ValueError):
        return False

def render(orchestrator, project_root, actor) -> None:
    page_header('Scientific QA', 'Issue-management dashboard for deterministic integrity and consistency checks.',
                icon=':material/fact_check:')
    state_banner(orchestrator, project_root); root = Path(project_root)
    allowed = orchestrator.available_actions(root)
    if st.button('Run deterministic scientific QA', type='primary', icon=':material/play_arrow:',
                 disabled=not allowed['run_scientific_qa']):
        try:
            with st.status('Running local deterministic auditors...', expanded=True):
                orchestrator.run_scientific_qa(root, actor=actor)
            st.success('Scientific QA completed without external requests.'); st.rerun()
        except Exception as exc: st.error(redact_exception(exc))
    render_agent_task_launcher(
        root, actor, task_type=AgentTaskType.SEMANTIC_QA_REVIEW,
        label='Run optional Semantic QA with Codex',
        purpose='Review supplied QA and result records for semantic concerns; deterministic QA remains primary.',
        key='agent_semantic_qa', context_policy=ContextPolicy.RESULTS_CONTEXT,
    )
    st.caption('Semantic findings use a separate optional lane and never replace deterministic findings.')
    report = load_json(root / 'audit' / 'scientific_qa_report.json', {})
    if not report: empty_state('No QA report', 'Apply verified revisions, then run the audit.'); return
    current = manuscript_report_current(root, report)
    if not current:
        st.error('Stale or unverifiable manuscript QA report. Rerun QA on the current document versions before importing decisions.')
    st.caption('Recorded report: ' + str(report.get('generated_at', 'Unknown')))
    severity = report.get('count_by_severity', {})
    kpis([(key.title(), severity.get(key, 0), None) for key in ('BLOCKER', 'CRITICAL', 'MAJOR')])
    kpis([('Minor', severity.get('MINOR', 0), None),
          ('Manual review', report.get('manual_review_count', 0), None),
          ('Recorded readiness', report.get('final_release_readiness', 'NOT_READY') if current else 'STALE', None)])
    issues = report.get('issues', [])
    scope = sha256(str(root.resolve()).encode()).hexdigest()[:16]
    st.caption('Counts describe the recorded audit, not a new inspection or final release approval.')
    with st.popover('Filters', icon=':material/filter_list:'):
        severities = st.multiselect('Severity', sorted({i.get('severity') for i in issues if i.get('severity')}), key=f'qa_severity_{scope}')
        categories = st.multiselect('Category', sorted({i.get('category') for i in issues if i.get('category')}), key=f'qa_category_{scope}')
        statuses = st.multiselect('Status', sorted({i.get('status') for i in issues if i.get('status')}), key=f'qa_status_{scope}')
        sections = st.multiselect('Section', sorted({i.get('section') for i in issues if i.get('section')}), key=f'qa_section_{scope}')
        unresolved = st.toggle('Unresolved only', value=True, key=f'qa_unresolved_{scope}')
    filtered = [i for i in issues if (not severities or i.get('severity') in severities)
                and (not categories or i.get('category') in categories)
                and (not statuses or i.get('status') in statuses)
                and (not sections or i.get('section') in sections)
                and (not unresolved or i.get('status') in {'OPEN', 'ACKNOWLEDGED'})]
    st.caption(f'{len(filtered)} of {len(issues)} recorded findings')
    if filtered:
        st.dataframe([{'ID': i['issue_id'], 'Severity': i.get('severity'), 'Category': i.get('category'),
                       'Status': i.get('status'), 'Section': i.get('section'),
                       'Description': i.get('description')} for i in filtered], hide_index=True)
        issue_id = st.selectbox('Issue', [i['issue_id'] for i in filtered], key=f'qa_issue_{scope}')
        item = next(i for i in filtered if i['issue_id'] == issue_id)
        with st.container(border=True, key='srs_blocker' if item.get('severity') == 'BLOCKER' else None):
            st.subheader(f"{item['issue_id']} · {item.get('severity')}", anchor=False)
            for label, key in [('Description', 'description'), ('Evidence', 'evidence'), ('Location', 'document_element_id'),
                               ('Related comments', 'related_comment_ids'), ('Related actions', 'related_action_ids'),
                               ('Resolution', 'resolution'), ('Verification', 'verified_by')]:
                st.markdown(f'**{label}:**'); st.write(item.get(key) or 'Not recorded')
    else: empty_state('No matching issues', 'Adjust the filters to inspect other findings.')
    download(root / 'audit' / 'qa_decision_template.json', 'Download decision package', 'qa_decision_download')
    upload = st.file_uploader('Completed QA decisions JSON', type=['json'], key=f'qa_decision_upload_{scope}')
    if st.button('Validate and import QA decisions', icon=':material/upload:',
                 disabled=not (current and allowed['import_qa_decisions'] and upload)):
        try:
            with TemporaryDirectory(dir=root.parent) as temp:
                orchestrator.import_qa_decisions(root, save_uploaded_file(upload, temp), actor=actor)
            st.success('Explicit QA decisions imported and reverified.'); st.rerun()
        except Exception as exc: st.error(redact_exception(exc))
    st.caption('Supported decisions: RESOLVE · ACCEPT_RISK · DEFER · NOT_APPLICABLE · NEED_MORE_EVIDENCE · MANUAL_CORRECTION_REQUIRED')
