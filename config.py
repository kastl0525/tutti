import os

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
BASE      = os.path.join(BASE_DIR, "marschmusik")
TEMP      = os.path.join(BASE_DIR, "temp")
DB_PATH   = os.path.join(BASE_DIR, "noten.db")

TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llava:7b"

PB_W, PB_H = 1680, 1264          # PocketBook Era U700 resolution
UDP_PORT        = 5001   # Server→Client broadcast (passiv)
UDP_FIND_PORT   = 5003   # Client→Server active discovery (Unicast-Antwort)
HTTP_PORT       = 5000

WEB_AUTH_FILE   = os.path.join(BASE_DIR, "web_auth.txt")   # gitignored, Login fürs Web-Interface
BACKUP_DIR      = os.path.join(BASE_DIR, "backups")
BACKUP_KEEP     = 7   # Anzahl der letzten Backups, die aufgehoben werden

INSTRUMENTS = [
    "Klarinette_Es","Klarinette_1","Klarinette_2","Klarinette_3",
    "Floete_1","Floete_2","Floete_Pikolo","Fagott_1",
    "Fluegelhorn_1","Fluegelhorn_2","Fluegelhorn_3",
    "Trompete_1","Trompete_2","Trompete_3",
    "Horn_1","Horn_2","Horn_3","Horn_4",
    "Posaune_1","Posaune_2","Posaune_3",
    "Bass_1","Bass_2",
    "Tenorhorn_1","Tenorhorn_2","Tenorhorn_3","Tenorhorn_Bariton",
    "Schlagwerk_Grosse_Trommel","Schlagwerk_Kleine_Trommel","Schlagwerk_Becken",
]

os.makedirs(BASE, exist_ok=True)
os.makedirs(TEMP, exist_ok=True)
