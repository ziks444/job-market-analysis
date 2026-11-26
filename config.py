from pathlib import Path


# Параметры поиска по локальному синтетическому каталогу
QUERY = 'Python Developer'
AREA_NAME = 'Москва'
PAGES = 5
PAGE_SIZE = 40
MAX_VACANCIES = 200
SEED = 42

# Результаты запуска хранятся в рабочем каталоге
RAW_DIR = Path('data/raw')
OUTPUT_FILE = Path('data/reports/vacancies.xlsx')

# Фиксированные параметры для демонстрационного пересчёта
USD_TO_RUB = 95.0
EUR_TO_RUB = 103.0
HOURS_PER_MONTH = 168
DAYS_PER_MONTH = 22
WEEKS_PER_MONTH = 4.3
