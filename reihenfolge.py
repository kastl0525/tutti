import sqlite3
conn = sqlite3.connect(r'C:\tutti\noten.db')
try:
    conn.execute("ALTER TABLE maersche ADD COLUMN reihenfolge INTEGER DEFAULT 0")
    conn.commit()
    print("Spalte hinzugefuegt!")
except Exception as e:
    print(f"Fehler: {e}")

# Bestehende Maersche nummerieren
rows = conn.execute("SELECT id, buch_id FROM maersche ORDER BY buch_id, name").fetchall()
buch_counter = {}
for row in rows:
    buch_id = row[1]
    buch_counter[buch_id] = buch_counter.get(buch_id, 0) + 1
    conn.execute("UPDATE maersche SET reihenfolge=? WHERE id=?", (buch_counter[buch_id], row[0]))
conn.commit()
conn.close()
print("Fertig!")