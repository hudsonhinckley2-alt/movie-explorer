"""Member C: genre list and genre comparison.

The genre column can hold one genre ("Drama") or several separated by
commas ("Drama, Romance"), as in the IMDb dataset. A movie counts toward
every genre it lists.
"""
import logging
import statistics

from .database import get_connection

logger = logging.getLogger(__name__)

# Wraps the genre string in commas and drops spaces, so "Drama, Romance"
# becomes ",Drama,Romance," and can be matched with LIKE '%,Drama,%'.
GENRE_MATCH = "(',' || REPLACE(genre, ' ', '') || ',') LIKE ?"


def split_genres(value):
    """Turn 'Drama, Romance' into ['Drama', 'Romance']."""
    if not value:
        return []
    return [g.strip() for g in str(value).split(",") if g.strip()]


def list_genres(db_path):
    """Return every distinct genre in the movies table, sorted A-Z."""
    connection = get_connection(db_path)
    try:
        rows = connection.execute(
            "SELECT DISTINCT genre FROM movies WHERE genre IS NOT NULL"
        ).fetchall()
    finally:
        connection.close()

    genres = set()
    for row in rows:
        genres.update(split_genres(row["genre"]))
    return sorted(genres)


def validate_compare_request(genres, known_genres, year_min, year_max):
    """Raise ValueError if the comparison request is not valid."""
    unique = list(dict.fromkeys(g.strip() for g in genres if g.strip()))
    if len(unique) < 2 or len(unique) > 3:
        raise ValueError("Pick 2 or 3 different genres to compare")
    unknown = [g for g in unique if g not in known_genres]
    if unknown:
        raise ValueError(f"Unknown genre(s): {unknown}")
    if year_min is not None and year_max is not None and year_min > year_max:
        raise ValueError("year_min must be less than or equal to year_max")
    return unique


def compare_genres(db_path, genres, year_min=None, year_max=None):
    """Return count, average and median rating for each genre.

    genres must already be validated (see validate_compare_request).
    """
    year_filter = ""
    year_params = []
    if year_min is not None:
        year_filter += " AND release_year >= ?"
        year_params.append(year_min)
    if year_max is not None:
        year_filter += " AND release_year <= ?"
        year_params.append(year_max)

    results = []
    connection = get_connection(db_path)
    try:
        for genre in genres:
            pattern = f"%,{genre.replace(' ', '')},%"
            rows = connection.execute(
                f"SELECT rating FROM movies "
                f"WHERE rating IS NOT NULL AND {GENRE_MATCH}{year_filter}",
                [pattern, *year_params],
            ).fetchall()
            ratings = [row["rating"] for row in rows]
            results.append({
                "genre": genre,
                "count": len(ratings),
                "avg_rating": round(statistics.mean(ratings), 2) if ratings else None,
                "median_rating": round(statistics.median(ratings), 2) if ratings else None,
                "min_rating": min(ratings) if ratings else None,
                "max_rating": max(ratings) if ratings else None,
            })
    finally:
        connection.close()

    logger.debug(f"Compared genres={genres}, years={year_min}-{year_max}")
    return results


def make_compare_cache_key(genres, year_min, year_max):
    """Same genres in any order share one cache entry."""
    return f"compare:{','.join(sorted(genres))}:{year_min}:{year_max}"
