import logging
import sqlite3

from .database import get_connection

logger = logging.getLogger(__name__)

STALE_CACHE_PATTERNS = ["search:*", "trends:*", "compare:*", "movies:*"]


def ensure_ratings_schema(db_path):
    connection = get_connection(db_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER NOT NULL,
                user_rating INTEGER NOT NULL CHECK (user_rating BETWEEN 1 AND 10),
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        columns = [row["name"] for row in connection.execute("PRAGMA table_info(movies)")]
        if "original_rating" not in columns:
            connection.execute("ALTER TABLE movies ADD COLUMN original_rating REAL")
        connection.commit()
    finally:
        connection.close()


def add_rating(db_path, movie_id, user_rating):
    ensure_ratings_schema(db_path)
    connection = get_connection(db_path)
    try:
        movie = connection.execute(
            "SELECT rating, original_rating FROM movies WHERE id = ?", (movie_id,)
        ).fetchone()
        if movie is None:
            raise LookupError(f"Movie {movie_id} not found")

        original = movie["original_rating"]
        if original is None:
            original = movie["rating"]
            connection.execute(
                "UPDATE movies SET original_rating = ? WHERE id = ?", (original, movie_id)
            )

        connection.execute(
            "INSERT INTO ratings (movie_id, user_rating, created_at) "
            "VALUES (?, ?, datetime('now'))",
            (movie_id, user_rating),
        )
        count, total = connection.execute(
            "SELECT COUNT(*), SUM(user_rating) FROM ratings WHERE movie_id = ?",
            (movie_id,),
        ).fetchone()

        if original is None:
            new_avg = total / count
        else:
            new_avg = (original + total) / (1 + count)
        new_avg = round(new_avg, 2)

        connection.execute(
            "UPDATE movies SET rating = ? WHERE id = ?", (new_avg, movie_id)
        )
        connection.commit()
    except sqlite3.Error as error:
        connection.rollback()
        logger.error(f"Failed to save rating for movie {movie_id}: {error}")
        raise
    finally:
        connection.close()

    return new_avg, count


def get_rating_history(db_path, movie_id):
    ensure_ratings_schema(db_path)
    connection = get_connection(db_path)
    try:
        movie = connection.execute(
            "SELECT 1 FROM movies WHERE id = ?", (movie_id,)
        ).fetchone()
        if movie is None:
            raise LookupError(f"Movie {movie_id} not found")

        rows = connection.execute(
            "SELECT user_rating, created_at FROM ratings "
            "WHERE movie_id = ? ORDER BY id DESC",
            (movie_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()