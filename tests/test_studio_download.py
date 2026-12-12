from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scholarly_revision.ui.components import common, studio


@pytest.fixture
def widgets(monkeypatch):
    fake = SimpleNamespace(session_state={'ui_language': 'en'},
                           download_button=Mock(), warning=Mock())
    monkeypatch.setattr(studio, 'st', fake)
    return fake


def _assert_blocked(widgets):
    kwargs = widgets.download_button.call_args.kwargs
    assert kwargs['disabled'] is True
    assert kwargs['data'] == b''
    widgets.warning.assert_called_once_with(
        'The artifact could not be read. Refresh the project and try again.'
    )


def test_disabled_download_never_inspects_or_reads_file(tmp_path, monkeypatch, widgets):
    artifact = tmp_path / 'synthetic.docx'
    artifact.write_bytes(b'Anonymous synthetic artifact')
    with monkeypatch.context() as patch:
        patch.setattr(Path, 'is_file', Mock(side_effect=AssertionError('unexpected stat')))
        patch.setattr(Path, 'read_bytes', Mock(side_effect=AssertionError('unexpected read')))
        studio.download(tmp_path, artifact, 'Download', 'test', disabled=True)
    kwargs = widgets.download_button.call_args.kwargs
    assert kwargs['disabled'] is True
    assert kwargs['data'] == b''
    widgets.warning.assert_not_called()


def test_enabled_download_uses_real_bytes(tmp_path, widgets):
    artifact = tmp_path / 'synthetic.docx'
    artifact.write_bytes(b'Anonymous synthetic artifact')
    studio.download(tmp_path, artifact, 'Download', 'test')
    kwargs = widgets.download_button.call_args.kwargs
    assert kwargs['disabled'] is False
    assert kwargs['data'] == artifact.read_bytes()
    assert kwargs['file_name'] == artifact.name
    widgets.warning.assert_not_called()


def test_missing_download_remains_disabled(tmp_path, widgets):
    studio.download(tmp_path, tmp_path / 'missing.docx', 'Download', 'test')
    kwargs = widgets.download_button.call_args.kwargs
    assert kwargs['disabled'] is True
    assert kwargs['data'] == b''
    widgets.warning.assert_not_called()


@pytest.mark.parametrize('locale, message', [
    ('en', 'The artifact could not be read. Refresh the project and try again.'),
    ('fa', 'خواندن فایل ممکن نبود. پروژه را تازه‌سازی کنید و دوباره تلاش کنید.'),
])
def test_unreadable_download_fails_closed(tmp_path, monkeypatch, widgets, locale, message):
    artifact = tmp_path / 'synthetic.docx'
    artifact.write_bytes(b'Anonymous synthetic artifact')
    widgets.session_state['ui_language'] = locale
    with monkeypatch.context() as patch:
        patch.setattr(Path, 'read_bytes', Mock(side_effect=PermissionError('private diagnostic')))
        studio.download(tmp_path, artifact, 'Download', 'test')
    kwargs = widgets.download_button.call_args.kwargs
    assert kwargs['disabled'] is True
    assert kwargs['data'] == b''
    widgets.warning.assert_called_once_with(message)


def test_legacy_download_wrapper_rejects_artifact_outside_project(tmp_path, widgets):
    project = tmp_path / 'project'
    project.mkdir()
    outside = tmp_path / 'outside.docx'
    outside.write_bytes(b'private synthetic sentinel')
    common.download_path(project, outside, label='Download', key='legacy')
    _assert_blocked(widgets)


def test_download_rejects_symlinked_artifact(tmp_path, widgets):
    project = tmp_path / 'project'
    outputs = project / 'outputs'
    outputs.mkdir(parents=True)
    outside = tmp_path / 'outside.docx'
    outside.write_bytes(b'private synthetic sentinel')
    linked = outputs / 'artifact.docx'
    linked.symlink_to(outside)
    studio.download(project, linked, 'Download', 'symlink-artifact')
    _assert_blocked(widgets)


def test_download_rejects_symlinked_parent_directory(tmp_path, widgets):
    project = tmp_path / 'project'
    project.mkdir()
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'artifact.docx').write_bytes(b'private synthetic sentinel')
    (project / 'outputs').symlink_to(outside, target_is_directory=True)
    studio.download(project, project / 'outputs' / 'artifact.docx', 'Download', 'symlink-parent')
    _assert_blocked(widgets)


def test_download_rejects_parent_traversal(tmp_path, widgets):
    project = tmp_path / 'project'
    (project / 'outputs').mkdir(parents=True)
    (project / 'outside.docx').write_bytes(b'private synthetic sentinel')
    studio.download(project, project / 'outputs' / '..' / 'outside.docx',
                    'Download', 'parent-traversal')
    _assert_blocked(widgets)
