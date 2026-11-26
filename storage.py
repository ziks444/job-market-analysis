from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


SOURCE = 'job-market-analysis.synthetic.v1'
TEXT_FIELDS = (
    'title', 'employer', 'salary_text', 'experience', 'employment', 'schedule',
    'working_hours', 'work_format', 'address', 'published_text', 'observed_at',
)


def synthetic_url(vacancy_id):
    return f'https://vacancies.example.invalid/vacancy/{vacancy_id}'


def save_raw(records, raw_dir, query):
    collected_at = datetime.now(timezone.utc)
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        'source': SOURCE,
        'query': query,
        'collected_at': collected_at.isoformat(timespec='seconds'),
        'count': len(records),
        'vacancies': records,
    }
    stream = NamedTemporaryFile(
        dir=raw_dir, prefix=f'vacancies_{collected_at:%Y%m%dT%H%M%SZ}_',
        suffix='.tmp', delete=False, mode='w', encoding='utf-8',
    )
    temporary_path = Path(stream.name)
    try:
        with stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        path = temporary_path.with_suffix('.json')
        temporary_path.rename(path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return path


def load_raw(path):
    payload = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(payload, dict) or payload.get('source') != SOURCE:
        raise ValueError('Ожидается JSON-снимок из синтетического каталога job-market-analysis.')
    query = payload.get('query')
    records = payload.get('vacancies')
    if not isinstance(query, str) or not isinstance(records, list) or payload.get('count') != len(records):
        raise ValueError('Некорректный запрос, список вакансий или счётчик записей.')

    seen_ids = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('Запись вакансии должна быть JSON-объектом.')
        vacancy_id = record.get('id')
        if (not isinstance(vacancy_id, str) or not vacancy_id.isascii()
                or not vacancy_id.isdecimal() or len(vacancy_id) > 10
                or vacancy_id.startswith('0') or vacancy_id in seen_ids
                or record.get('url') != synthetic_url(vacancy_id)):
            raise ValueError('Ожидаются уникальные идентификаторы и адреса синтетических вакансий.')
        if any(not isinstance(record.get(field, ''), str) for field in TEXT_FIELDS):
            raise ValueError(f'Текстовые поля записи {vacancy_id} должны быть строками.')
        skills = record.get('skills', [])
        if not isinstance(skills, list) or any(not isinstance(skill, str) for skill in skills):
            raise ValueError(f'Навыки записи {vacancy_id} должны быть списком строк.')
        if record.get('salary_type') not in (None, 'net', 'gross'):
            raise ValueError(f'Некорректный тип оплаты в записи {vacancy_id}.')
        if record.get('observed_at'):
            try:
                datetime.fromisoformat(record['observed_at'])
            except ValueError as exc:
                raise ValueError(f'Некорректное время наблюдения в записи {vacancy_id}.') from exc
        seen_ids.add(vacancy_id)
    return query, records
