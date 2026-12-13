"""Tests for the installed employee_events package (SQL queries)."""
import pandas as pd
import pytest

from employee_events import Employee, Team


@pytest.fixture(params=[Employee, Team])
def model(request):
    return request.param()


def test_names_returns_name_id_pairs(model):
    names = model.names()
    assert len(names) > 0
    assert all(isinstance(name, str) and isinstance(entity_id, int) for name, entity_id in names)


def test_username_matches_names(model):
    name, entity_id = model.names()[0]
    assert model.username(entity_id) == [(name,)]


def test_event_counts_are_sorted_by_date(model):
    counts = model.event_counts(1)
    assert list(counts.columns) == ['event_date', 'positive_events', 'negative_events']
    assert counts['event_date'].is_monotonic_increasing
    assert len(counts) > 0


def test_notes_have_date_and_text(model):
    notes = model.notes(1)
    assert list(notes.columns) == ['note_date', 'note']


def test_model_data_is_a_dataframe_with_model_features(model):
    data = model.model_data(1)
    assert isinstance(data, pd.DataFrame)
    assert list(data.columns) == ['positive_events', 'negative_events']


def test_team_model_data_has_one_row_per_member():
    team = Team()
    members = Employee().query("SELECT COUNT(*) FROM employee WHERE team_id = 1")[0][0]
    assert len(team.model_data(1)) == members
