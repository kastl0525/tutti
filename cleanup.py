import sqlite3

INSTRUMENTS = [
    "Klarinette_Es","Klarinette_1","Klarinette_2","Klarinette_3",
    "Floete_1","Floete_2","Floete_Pikolo","Fagott_1",
    "Fluegelhorn_1","Fluegelhorn_2","Fluegelhorn_3",
    "Trompete_1","Trompete_2","Trompete_3",
    "Horn_1","Horn_2","Horn_3","Horn_4",
    "Posaune_1","Posaune_2","Posaune_3",
    "Bass_1","Bass_2",
    "Tenorhorn_1","Tenorhorn_2","Tenorhorn_3","Tenorhorn_Bariton",
    "Schlagwerk_Grosse_Trommel","Schlagwerk_Kleine_Trommel","Schlagwerk_Becken"
]

conn = sqlite3.connect(r'C:\tutti\noten.db')
for instr in INSTRUMENTS:
    row = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (instr,)).fetchone()
    if row:
        conn.execute("DELETE FROM stimmen WHERE marsch_id IN (SELECT id FROM maersche WHERE buch_id=?)", (row[0],))
        conn.execute("DELETE FROM maersche WHERE buch_id=?", (row[0],))
        conn.execute("DELETE FROM marschbuecher WHERE id=?", (row[0],))
        print(f"Entfernt: {instr}")
conn.commit()
conn.close()
print("Fertig!")