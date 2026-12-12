import pytest

from scholarly_revision.models.project_state import ProjectState
from scholarly_revision.ui.i18n import next_action_for_state


@pytest.mark.parametrize('state', list(ProjectState))
def test_next_action_for_every_workflow_state_is_localized(state: ProjectState) -> None:
    english = next_action_for_state(state, {'ui_language': 'en'})
    persian = next_action_for_state(state, {'ui_language': 'fa'})
    assert english
    assert persian
    assert english != persian


def test_next_action_for_intake_review_uses_persian_copy() -> None:
    translated = next_action_for_state(ProjectState.INTAKE_REVIEW, {'ui_language': 'fa'})
    assert translated == 'هشدارهای دریافت را برطرف و مرزبندی نظرات را تأیید کنید.'


def test_unknown_next_action_uses_localized_safe_fallback() -> None:
    assert next_action_for_state('UNKNOWN', {'ui_language': 'fa'}) == 'اقدام بعدی گردش کار را بررسی کنید.'
