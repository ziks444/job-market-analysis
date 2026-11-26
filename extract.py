"""Generate and collect fictional job postings without external sources."""

from datetime import date, timedelta
from random import Random

from config import AREA_NAME, PAGE_SIZE
from storage import synthetic_url


ROLES = (
    ('Python Developer', ('Python', 'Git', 'pytest', 'FastAPI', 'PostgreSQL', 'Docker', 'SQL')),
    ('Инженер данных', ('Python', 'SQL', 'Airflow', 'dbt', 'PostgreSQL', 'Docker', 'Spark')),
    ('Аналитик данных', ('SQL', 'Python', 'pandas', 'Excel', 'Power BI', 'Статистика')),
)
EXPERIENCE = ('не требуется', '1–3 года', '3–6 лет', 'более 6 лет')
FORMATS = ('на месте работодателя', 'гибрид', 'удалённо')
SALARY_SCENARIOS = (
    (None, None, None, None),
    (120_000, '₽', 'за месяц', 'gross'),
    (135_000, '₽', 'за месяц', 'net'),
    (900, '₽', 'за час', 'net'),
    (8_000, '₽', 'за смену', 'gross'),
    (26_000, '₽', 'в неделю', 'net'),
    (1_800, '$', 'за месяц', 'gross'),
    (1_600, '€', 'за месяц', 'net'),
    (100_000, '₽', 'за проект', None),
)
DEMO_DATE = date(2026, 1, 31)
MONTHS = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
          'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря')
VACANCIES_PER_ROLE = 300


def generate_vacancies(seed):
    rng = Random(seed)
    for index in range(VACANCIES_PER_ROLE * len(ROLES)):
        title, skills = ROLES[index % len(ROLES)]
        employer = f'Учебная компания №{rng.randint(1, 18):02d}'
        experience_index = rng.choices(range(len(EXPERIENCE)), weights=(2, 5, 4, 1))[0]
        published = DEMO_DATE - timedelta(days=rng.randrange(30))
        amount, currency, period, tax = SALARY_SCENARIOS[rng.randrange(len(SALARY_SCENARIOS))]
        salary = ''
        if amount is not None:
            low = amount * (3 + experience_index) // 4
            high = low * 5 // 4
            salary = f'от {low:,} до {high:,} {currency} {period}'.replace(',', ' ')
        vacancy_id = seed * 1000 + index + 1
        yield {
            'id': str(vacancy_id),
            'url': synthetic_url(vacancy_id),
            'title': title,
            'employer': employer,
            'salary_text': salary,
            'salary_type': tax,
            'experience': EXPERIENCE[experience_index],
            'employment': f'Тип занятости\n{rng.choice(("Полная занятость", "Частичная занятость", "Стажировка"))}',
            'schedule': 'График: 5/2',
            'working_hours': 'Рабочие часы: 8',
            'work_format': f'Формат работы: {rng.choice(FORMATS)}',
            'skills': rng.sample(skills, k=rng.randint(2, 5)),
            'address': AREA_NAME,
            'published_text': f'Вакансия опубликована {published.day} {MONTHS[published.month - 1]} {published.year}',
            'observed_at': f'{DEMO_DATE.isoformat()}T12:00:00',
        }


def collect_vacancies(query, pages, max_vacancies, seed):
    """Filter the synthetic catalog before applying pagination and the result limit."""
    terms = query.casefold().split()
    limit = min(pages * PAGE_SIZE, max_vacancies)
    records = []
    for record in generate_vacancies(seed):
        searchable = ' '.join((record['title'], *record['skills'])).casefold()
        if all(term in searchable for term in terms):
            records.append(record)
            if len(records) == limit:
                break
    return records
