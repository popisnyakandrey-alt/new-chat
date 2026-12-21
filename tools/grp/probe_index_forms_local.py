"""Safe local regression check for parameterized SQL queries.

This script uses an in-memory SQLite database and never sends requests to a
remote service. It verifies that values are treated as data, not SQL syntax.

    python3 probe_index_forms.py
"""
import sqlite3


def main():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE records (unp TEXT, note TEXT)')
    db.execute('INSERT INTO records VALUES (?, ?)', ('100682474', 'sample'))

    # Bound parameters ensure the supplied value is treated as data.
    cases = [
        ('existing value', '100682474', True),
        ('missing value', 'not-present', False),
        ('SQL-looking value', "x' OR 1=1--", False),
    ]
    for label, value, expected in cases:
        row = db.execute('SELECT 1 FROM records WHERE unp = ?', (value,)).fetchone()
        actual = row is not None
        print(f'{label}: matched={actual}; expected={expected}')
        assert actual == expected

    db.close()
    print('Local parameterization checks completed.')


if __name__ == '__main__':
    main()
