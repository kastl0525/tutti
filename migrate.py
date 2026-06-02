import sqlite3
conn = sqlite3.connect(r'C:\tutti\noten.db')
try:
    conn.execute("ALTER TABLE maersche ADD COLUMN anzeigenummer TEXT DEFAULT ''")
    conn.commit()
    print('Spalte anzeigenummer hinzugefuegt!')
except Exception as e:
    print(f'Info: {e}')
conn.close()
print('Fertig.')