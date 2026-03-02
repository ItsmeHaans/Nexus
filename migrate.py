import sqlite3

conn = sqlite3.connect('database.db')
cur = conn.cursor()

cols = [row[1] for row in cur.execute('PRAGMA table_info(clients)').fetchall()]
print('Existing columns:', cols)

migrations = [
    ('progress',   "ALTER TABLE clients ADD COLUMN progress VARCHAR DEFAULT 'No Progress'"),
    ('deadline',   "ALTER TABLE clients ADD COLUMN deadline DATETIME"),
    ('sort_order', "ALTER TABLE clients ADD COLUMN sort_order INTEGER DEFAULT 0"),
]

for col, sql in migrations:
    if col not in cols:
        cur.execute(sql)
        print(f'Added: {col}')
    else:
        print(f'Skip (exists): {col}')

conn.commit()
conn.close()
print('Done!')