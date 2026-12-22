import sqlite3
import csv
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nyamal.db"

entries = [
    ("dialect", "Nuer", "Nuer", "A Nilotic language of South Sudan and neighboring communities.", "documented-language-name"),
    ("heritage", "Mäc", "Cow / cattle", "Cattle have historical social and cultural significance among Nuer communities; meaning and usage vary by dialect and context.", "community-submitted"),
    ("translation", "Mal", "Good / well", "Requires regional dialect context; pronunciation and exact usage should be verified.", "community-submitted"),
]

dialects = [
    ("Lou", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Jikany", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Gawaar", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Dok", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Nyuong", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Leek", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Bul", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Jagei", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Thiang", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
    ("Lak", None, "community-list", "Regional classification and boundaries require native-speaker verification.", "Community-provided list"),
]

knowledge = [
    ("Cattle culture", "heritage", "unspecified", "South Sudan and diaspora", "", "Cattle have important social, economic and expressive meanings across Nuer communities.", "Exact meanings, ceremonies and usage vary by community and generation. This is an overview and requires cultural-expert review.", "Needs scholarly and native-speaker sources", "needs-review"),
    ("Respectful communication", "norms", "unspecified", "Nuer communities", "", "Respect for elders and family relationships shapes greeting and address practices.", "Specific forms of address vary by dialect, family and region.", "Needs community and native-speaker sources", "needs-review"),
]

with sqlite3.connect(DB_PATH) as db:
    db.execute("CREATE TABLE IF NOT EXISTS nuer_entries (id INTEGER PRIMARY KEY AUTOINCREMENT, entry_type TEXT NOT NULL, nuer TEXT NOT NULL, english TEXT, notes TEXT, source_status TEXT NOT NULL DEFAULT 'community-submitted', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    db.execute("CREATE TABLE IF NOT EXISTS nuer_dialects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, region TEXT, status TEXT NOT NULL DEFAULT 'community-list', notes TEXT, source TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    db.execute("""CREATE TABLE IF NOT EXISTS nuer_knowledge (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL,
        dialect TEXT NOT NULL DEFAULT 'unspecified', region TEXT NOT NULL DEFAULT 'unspecified',
        nuer_text TEXT, english_text TEXT, notes TEXT, source TEXT, contributor_id INTEGER,
        verification_status TEXT NOT NULL DEFAULT 'unverified', conflict_status TEXT NOT NULL DEFAULT 'none',
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    for entry in entries:
        if not db.execute("SELECT 1 FROM nuer_entries WHERE nuer = ? AND english = ?", (entry[1], entry[2])).fetchone():
            db.execute(
                "INSERT INTO nuer_entries(entry_type, nuer, english, notes, source_status) VALUES (?, ?, ?, ?, ?)",
                entry,
            )
    for dialect in dialects:
        db.execute(
            "INSERT OR IGNORE INTO nuer_dialects(name, region, status, notes, source) VALUES (?, ?, ?, ?, ?)",
            dialect,
        )
    for item in knowledge:
        title, category, dialect, region, nuer_text, english_text, notes, source, status = item
        db.execute(
            """INSERT OR IGNORE INTO nuer_knowledge
            (title, category, dialect, region, nuer_text, english_text, notes, source, verification_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (title, category, dialect, region, nuer_text, english_text, notes, source, status),
        )

    dictionary_path = Path(__file__).resolve().parent / "data" / "thok_naath_dictionary.csv"
    if dictionary_path.is_file():
        with dictionary_path.open(encoding="utf-8-sig", newline="") as source_file:
            for row in csv.DictReader(source_file):
                nuer = (row.get("nuer") or "").strip()
                english = (row.get("english") or "").strip()
                if not nuer or not english:
                    continue
                exists = db.execute(
                    "SELECT 1 FROM nuer_entries WHERE nuer=? AND english=? AND source_status='Nuer Lexicon snapshot' LIMIT 1",
                    (nuer, english),
                ).fetchone()
                if not exists:
                    part = (row.get("part_of_speech") or "not specified").strip()
                    db.execute(
                        "INSERT INTO nuer_entries(entry_type,nuer,english,notes,source_status) VALUES(?,?,?,?,?)",
                        ("dictionary", nuer, english, f"Part of speech: {part}. Imported from the user-provided Nuer-English Dictionary HTML snapshot. Dialect and usage may vary; confirm with fluent speakers.", "Nuer Lexicon snapshot"),
                    )
print("Seed data and Thok Naath dictionary added.")
