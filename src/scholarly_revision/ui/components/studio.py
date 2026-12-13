'''Native Streamlit components used across the Phase 9 workspace.'''
from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Iterable
import streamlit as st
from scholarly_revision.services.gap_analysis_service import read_json
from scholarly_revision.ui.i18n import language

def page_header(title: str, description: str, *, icon: str = ':material/article:') -> None:
    with st.container(horizontal=True, vertical_alignment='center'):
        st.markdown(f'## {icon} {title}')
    st.caption(description)

def empty_state(title: str, message: str, *, icon: str = ':material/inbox:') -> None:
    with st.container(border=True):
        st.subheader(title, anchor=False)
        st.info(message, icon=icon)

def banner(kind: str, message: str) -> None:
    method = {'success': st.success, 'warning': st.warning,
              'blocker': st.error, 'information': st.info}[kind]
    icon = {'success': ':material/check_circle:', 'warning': ':material/warning:',
            'blocker': ':material/error:', 'information': ':material/info:'}[kind]
    with st.container(border=True, key=f'srs_{"info" if kind == "information" else kind}'):
        method(message, icon=icon)

def kpis(items: Iterable[tuple[str, Any, str | None]]) -> None:
    with st.container(horizontal=True):
        for label, value, help_text in items:
            st.metric(label, value, help=help_text, border=True)

def load_json(path: str | Path, default: Any) -> Any:
    source = Path(path)
    if not source.is_file():
        return default
    try:
        return read_json(source)
    except (OSError, ValueError):
        return default

def download(project_root: str | Path, path: str | Path, label: str, key: str, *, disabled: bool = False) -> None:
    root_input = Path(project_root).expanduser()
    source = Path(path).expanduser()
    data = b''
    available = False
    # Disabled controls must not inspect or read an artifact.
    if not disabled:
        try:
            if root_input.is_symlink():
                raise ValueError('project root must not be a symbolic link')
            root = root_input.resolve(strict=True)
            if not root.is_dir():
                raise ValueError('project root is not a directory')
            if '..' in source.parts:
                raise ValueError('artifact path contains parent traversal')
            if not source.is_absolute():
                source = root / source
            source = Path(os.path.abspath(source))
            try:
                relative = source.relative_to(root)
            except ValueError as exc:
                raise ValueError('artifact is outside the active project') from exc
            if not relative.parts:
                raise ValueError('artifact path does not identify a file')
            current = root
            for part in relative.parts:
                if part in {'', '.', '..'}:
                    raise ValueError('artifact path is not canonical')
                current = current / part
                if current.is_symlink():
                    raise ValueError('artifact path contains a symbolic link')
            resolved = current.resolve(strict=True)
            if not resolved.is_relative_to(root) or not resolved.is_file():
                raise ValueError('artifact is not a regular project file')
            data = resolved.read_bytes()
            available = True
        except FileNotFoundError:
            pass
        except (OSError, ValueError, RuntimeError):
            st.warning('خواندن فایل ممکن نبود. پروژه را تازه‌سازی کنید و دوباره تلاش کنید.'
                       if language(st.session_state) == 'fa' else
                       'The artifact could not be read. Refresh the project and try again.')
    st.download_button(label, data=data, file_name=Path(path).name,
                       mime='application/octet-stream', icon=':material/download:',
                       key=key, disabled=not available)

def state_banner(orchestrator: Any, project_root: str | Path) -> dict[str, Any]:
    data = orchestrator.dashboard(project_root)
    if data.get('project_status') == 'BLOCKED':
        banner('blocker', ' · '.join(data.get('blockers') or ['Project is blocked.']))
    elif data.get('project_status') == 'RELEASED':
        banner('success', 'This project has an immutable local release.')
    return data

def safe_text(value: Any) -> str:
    return '' if value is None else str(value)
