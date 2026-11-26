import re

from marts import MARTS, MARTS_FILE


def test_every_mart_is_created_in_sql():
    sql = MARTS_FILE.read_text(encoding='utf-8')
    created = re.findall(r'CREATE VIEW (\w+)', sql)

    assert sorted(m for m in created if m.startswith('mart_')) == sorted(MARTS)


def test_every_view_is_dropped_before_create():
    sql = MARTS_FILE.read_text(encoding='utf-8')
    created = set(re.findall(r'CREATE VIEW (\w+)', sql))
    drop_block = re.search(r'DROP VIEW IF EXISTS(.*?);', sql, re.S).group(1)
    dropped = {name.strip() for name in drop_block.split(',')}

    assert created <= dropped
