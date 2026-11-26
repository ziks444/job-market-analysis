import argparse
import csv
from pathlib import Path

from psycopg import sql

from load import connect

MARTS_FILE = Path(__file__).parent / 'sql' / 'marts.sql'
MARTS_DIR = 'data/marts'

MARTS = [
    'mart_salary_by_experience',
    'mart_salary_by_work_format',
    'mart_top_skills',
    'mart_skill_salary_premium',
    'mart_entry_level',
    'mart_daily_publications',
    'mart_top_employers',
]


def apply_marts(conn):
    #Пересоздание витрин (представлений) в базе
    conn.execute(MARTS_FILE.read_text(encoding='utf-8'))
    conn.commit()


def export_csv(conn, mart, out_dir):
    #Выгрузка витрины в CSV (UTF-8 с BOM, чтобы Excel открывал кириллицу)
    cur = conn.execute(sql.SQL("SELECT * FROM {}").format(sql.Identifier(mart)))
    columns = [d.name for d in cur.description]
    rows = cur.fetchall()

    path = Path(out_dir) / f"{mart}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(
            ["'" + cell if isinstance(cell, str) and cell.lstrip()[:1] in ('=', '+', '-', '@') else cell
             for cell in row]
            for row in rows
        )
    return path, len(rows)


def main():
    parser = argparse.ArgumentParser(description='Пересоздание SQL-витрин и выгрузка их в CSV')
    parser.add_argument('--out', default=MARTS_DIR, help='папка для CSV')
    args = parser.parse_args()

    with connect() as conn:
        apply_marts(conn)
        for mart in MARTS:
            path, count = export_csv(conn, mart, args.out)
            print(f"{mart}: {count} строк -> {path}")


if __name__ == '__main__':
    main()
