import json

import pytest

from storage import load_raw, save_raw, synthetic_url


def test_save_and_load_raw(tmp_path):
    records = [{'id': '1', 'url': synthetic_url(1), 'title': 'Аналитик данных', 'skills': ['SQL', 'Python']}]

    path = save_raw(records, tmp_path / 'raw', 'аналитик данных')

    assert path.exists()
    assert path.parent == tmp_path / 'raw'
    query, loaded = load_raw(path)
    assert query == 'аналитик данных'
    assert loaded == records


def test_snapshots_do_not_overwrite_each_other(tmp_path):
    assert save_raw([], tmp_path, 'one') != save_raw([], tmp_path, 'two')
    assert len(list(tmp_path.glob('*.json'))) == 2


def test_legacy_snapshot_is_rejected(tmp_path):
    path = tmp_path / 'legacy.json'
    path.write_text(json.dumps({'query': 'demo', 'vacancies': []}), encoding='utf-8')
    with pytest.raises(ValueError, match='синтетического каталога'):
        load_raw(path)


@pytest.mark.parametrize('records', [
    [{'id': '1', 'url': 'https://external.invalid/vacancy/1'}],
    [{'id': '2', 'url': synthetic_url(3)}],
    [{'id': '4', 'url': synthetic_url(4)}] * 2,
])
def test_invalid_synthetic_identity_is_rejected(tmp_path, records):
    path = save_raw(records, tmp_path, 'demo')
    with pytest.raises(ValueError, match='идентификаторы'):
        load_raw(path)
