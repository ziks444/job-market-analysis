import argparse
from collections import Counter
from pathlib import Path

import pandas as pd

import config
from extract import collect_vacancies
from report import build_excel_report
from storage import save_raw, load_raw
from transform import normalize_vacancy


def positive_int(text):
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError('требуется целое число больше нуля')
    return value


def parse_args():
    parser = argparse.ArgumentParser(description='Сбор и анализ синтетических вакансий')
    parser.add_argument('--query', default=config.QUERY, help='поиск по названиям и навыкам')
    parser.add_argument('--pages', type=positive_int, default=config.PAGES,
                        help=f'сколько локальных страниц по {config.PAGE_SIZE} записей обработать')
    parser.add_argument('--max', type=positive_int, default=config.MAX_VACANCIES, help='максимум вакансий')
    parser.add_argument('--seed', type=int, default=config.SEED,
                        metavar='0..9999999', help='начальное значение генератора')
    parser.add_argument('--from-raw', metavar='PATH',
                        help='построить отчёт по сохранённому синтетическому JSON')
    parser.add_argument('--output', type=Path, default=config.OUTPUT_FILE, help='путь к Excel-файлу')
    args = parser.parse_args()
    if not 0 <= args.seed <= 9_999_999:
        parser.error('--seed должен быть от 0 до 9999999')
    if args.output.suffix.lower() != '.xlsx':
        parser.error('--output должен указывать файл с расширением .xlsx')
    return args


def main():
    args = parse_args()

    if args.from_raw:
        try:
            query, records = load_raw(args.from_raw)
        except (OSError, ValueError) as exc:
            raise SystemExit(f'Ошибка чтения снимка: {exc}') from exc
        print(f"Загружено из {args.from_raw}: {len(records)} вакансий")
    else:
        query = args.query
        records = collect_vacancies(query, args.pages, args.max, args.seed)
        if records:
            path = save_raw(records, config.RAW_DIR, query)
            print(f'Синтетические данные сохранены: {path}')

    if not records:
        print('По запросу нет синтетических вакансий.')
        return

    df = pd.DataFrame([normalize_vacancy(r) for r in records])
    with_salary = df[df['Зарплата (avg, руб/мес)'].notna()]

    period_counts = Counter(with_salary['Исходный период'])
    currency_counts = Counter(with_salary['Исходная валюта'])

    print("\n" + "=" * 60)
    print(f"Всего вакансий: {len(df)}")
    print(f"С указанной зарплатой: {len(with_salary)}")
    print("Периоды зарплат:")
    for period, count in period_counts.items():
        print(f"  {period}: {count}")
    print("Валюты:")
    for curr, count in currency_counts.items():
        print(f"  {curr}: {count}")
    print("=" * 60)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    build_excel_report(df, query or 'все вакансии', config.AREA_NAME, currency_counts, period_counts, args.output)
    print(f"\nФайл сохранен: {args.output}")


if __name__ == '__main__':
    main()
