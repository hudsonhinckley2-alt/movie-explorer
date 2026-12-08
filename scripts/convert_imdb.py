import os, shutil
import pandas as pd

df = pd.read_csv("data/imdb_movies.csv", low_memory=False, encoding_errors="replace")

def pick(options):
    low = {c.lower(): c for c in df.columns}
    return next((low[o] for o in options if o in low), None)

title = pick(["original_title", "title"])
year = pick(["year", "release_year"])
rating = pick(["avg_vote", "rating", "vote_average"])
genre = pick(["genre", "genres"])
votes = pick(["votes", "vote_count"])

out = pd.DataFrame({
    "title": df[title],
    "release_year": pd.to_numeric(df[year], errors="coerce"),
    "rating": pd.to_numeric(df[rating], errors="coerce"),
    "genre": df[genre].astype(str).str.split(",").str[0].str.strip(),
})
if votes:
    out = out[pd.to_numeric(df[votes], errors="coerce") >= 10000]
out = out.dropna()
out["release_year"] = out["release_year"].astype(int)

sample = "fixtures/sample_movies.csv"
backup = "fixtures/sample_movies_backup.csv"
if not os.path.exists(backup):
    shutil.copy(sample, backup)
cols = pd.read_csv(backup, nrows=0).columns
if "id" in cols:
    out.insert(0, "id", range(len(out)))
out[[c for c in cols if c in out.columns]].to_csv(sample, index=False)
print(f"Done: {len(out)} movies, {out['release_year'].nunique()} years, {out['genre'].nunique()} genres")
