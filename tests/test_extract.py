from config import PAGE_SIZE
from extract import collect_vacancies
from storage import synthetic_url


def test_repeatable_collection_filters_before_paginating():
    records = collect_vacancies('  ИНЖЕНЕР данных ', pages=1, max_vacancies=200, seed=42)
    assert len(records) == PAGE_SIZE
    assert records == collect_vacancies('инженер данных', pages=1, max_vacancies=200, seed=42)
    assert {record['title'] for record in records} == {'Инженер данных'}
    assert len({record['id'] for record in records}) == PAGE_SIZE
    assert all(record['url'] == synthetic_url(record['id']) for record in records)


def test_vacancy_ids_survive_filters_and_are_separate_by_seed():
    all_records = collect_vacancies('', pages=50, max_vacancies=900, seed=42)
    python_records = collect_vacancies('Python Developer', pages=2, max_vacancies=3, seed=42)
    separate_records = collect_vacancies('Python Developer', pages=2, max_vacancies=3, seed=43)
    assert len(python_records) == 3
    assert all(record in all_records for record in python_records)
    assert set(record['id'] for record in python_records).isdisjoint(record['id'] for record in separate_records)
    assert collect_vacancies('нет такой профессии', pages=2, max_vacancies=30, seed=42) == []
