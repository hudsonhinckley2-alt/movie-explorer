import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "fixtures" / "sample_movies.csv"
DB_PATH = ROOT / "data" / "movies.db"

DB_PATH.parent.mkdir(exist_ok=True)
df = pd.read_csv(CSV_PATH)

conn = sqlite3.connect(DB_PATH)
df.to_sql("movies", conn, if_exists="replace", index=True, index_label="id")
conn.execute("""
CREATE TABLE IF NOT EXISTS ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id INTEGER NOT NULL,
    user_rating INTEGER NOT NULL CHECK (user_rating BETWEEN 1 AND 10),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()
conn.close()

print(f"Loaded {len(df)} movies into {DB_PATH}")
print("Columns:", list(df.columns))
for col in ["year", "release_year", "genre", "genres"]:
    if col in df.columns:
        print(f"Unique values in {col}: {df[col].nunique()}")
