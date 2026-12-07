import io
import logging

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from data_pipeline import create_cleaning_report, process_data, validate_dataframe
from src import (
    HealthResponse,
    MovieCache,
    MovieDataResponse,
    MovieProcessingReport,
    MovieStorage,
    MovieUploadInfo,
    ProcessConfig,
    log_requests,
    setup_logging,
)
from src.storage import MOVIE_COLUMNS

setup_logging(verbose=True)
logger = logging.getLogger(__name__)

app = FastAPI(title="Movie API", version="3.0.0")
app.middleware("http")(log_requests)

storage = MovieStorage()
cache = MovieCache()


@app.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok", "version": app.version}


@app.post("/upload", response_model=MovieUploadInfo)
async def upload_movies(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        logger.warning(f"Rejected unsupported file: {file.filename}")
        raise HTTPException(status_code=400, detail="Only .csv files are supported")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
        logger.warning(f"Could not parse {file.filename}: {error}")
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {error}")

    if set(df.columns) != set(MOVIE_COLUMNS) or len(df.columns) != len(MOVIE_COLUMNS):
        logger.warning(f"Wrong columns in {file.filename}: {list(df.columns)}")
        raise HTTPException(status_code=400, detail=f"Columns must be exactly {MOVIE_COLUMNS}")
    if df.empty:
        logger.warning(f"No data rows in {file.filename}")
        raise HTTPException(status_code=400, detail="CSV has no data rows")

    df = df[MOVIE_COLUMNS]
    storage.save(df)
    cache.invalidate()
    logger.info(f"Uploaded movies: filename={file.filename}, rows={len(df)}")

    return {
        "filename": file.filename,
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": list(df.columns),
    }


@app.get("/movies", response_model=MovieDataResponse)
def get_movies(limit: int = Query(default=100, ge=1)):
    cached = cache.get(limit)
    if cached is not None:
        logger.info(f"Cache hit: limit={limit}")
        return cached

    data = storage.select_columns(MOVIE_COLUMNS, limit=limit)
    total_rows = storage.count_movies()
    response = {"data": data, "total_rows": total_rows}

    cache.set(limit, response)
    logger.info(f"Retrieved movies: returned_rows={len(data)}")
    return response


@app.get("/movies/search", response_model=list[dict])
def query_movies(
    columns: list[str] = Query(default=["title"]),
    min_rating: float = Query(default=0, ge=0, le=10),
    limit: int = Query(default=100, ge=1),
):
    try:
        results = storage.query_movies(columns, min_rating, limit)
    except ValueError as error:
        logger.warning(f"Invalid search: {error}")
        raise HTTPException(status_code=400, detail=str(error))

    logger.info(
        f"Queried movies: columns={columns}, min_rating={min_rating}, "
        f"returned_rows={len(results)}"
    )
    return results


@app.post("/movies/process", response_model=MovieProcessingReport)
def process_movies(config: ProcessConfig):
    df = storage.get()
    if df.empty:
        logger.warning("Process requested but no movies are stored")
        raise HTTPException(status_code=400, detail="No movies stored")

    config_dict = config.model_dump()
    required_columns = config_dict["validation"]["required_columns"]
    numeric_columns = config_dict["validation"]["numeric_columns"]

    missing = [col for col in numeric_columns if col not in df.columns]
    if missing:
        logger.warning(f"Numeric columns not found: {missing}")
        raise HTTPException(status_code=400, detail=f"Numeric columns not found: {missing}")

    try:
        df_valid = validate_dataframe(df, required_columns, numeric_columns)
        validation_rows_removed = len(df) - len(df_valid)
        df_before = df_valid.copy()

        df_processed = process_data(df_valid, config_dict)
        report = create_cleaning_report(df_before, df_processed)
    except ValueError as error:
        logger.warning(f"Processing failed: {error}")
        raise HTTPException(status_code=400, detail=str(error))

    storage.save(df_processed)
    cache.invalidate()
    logger.info(
        f"Processed movies: validation_removed={validation_rows_removed}, "
        f"rows_before={len(df_before)}, rows_after={len(df_processed)}"
    )

    return {
        "validation_rows_removed": validation_rows_removed,
        "cleaning_report": report,
    }


# ---------- Member C: genre list + genre comparison ----------
import json

from src.genres import (
    compare_genres,
    list_genres,
    make_compare_cache_key,
    validate_compare_request,
)

CACHE_TTL_SECONDS = 90


@app.get("/genres")
def get_genres():
    """All genres in the database, used to fill the dropdowns."""
    key = "genres:all"
    cached = cache.client.get(key)
    if cached is not None:
        logger.info("Cache hit: genres")
        return {**json.loads(cached), "cached": True}

    response = {"genres": list_genres(storage.db_path)}
    cache.client.set(key, json.dumps(response), ex=CACHE_TTL_SECONDS)
    logger.info(f"Listed genres: count={len(response['genres'])}")
    return {**response, "cached": False}


@app.get("/genres/compare")
def get_genre_comparison(
    genres: list[str] = Query(..., description="2 or 3 genres, e.g. ?genres=Drama&genres=Comedy"),
    year_min: int | None = Query(default=None, ge=1800, le=2100),
    year_max: int | None = Query(default=None, ge=1800, le=2100),
):
    """Compare 2-3 genres side by side on the same rating measures."""
    try:
        genres = validate_compare_request(
            genres, list_genres(storage.db_path), year_min, year_max
        )
    except ValueError as error:
        logger.warning(f"Invalid genre comparison: {error}")
        raise HTTPException(status_code=400, detail=str(error))

    key = make_compare_cache_key(genres, year_min, year_max)
    cached = cache.client.get(key)
    if cached is not None:
        logger.info(f"Cache hit: {key}")
        return {**json.loads(cached), "cached": True}

    response = {
        "year_min": year_min,
        "year_max": year_max,
        "genres": compare_genres(storage.db_path, genres, year_min, year_max),
    }
    cache.client.set(key, json.dumps(response), ex=CACHE_TTL_SECONDS)
    logger.info(f"Compared genres: {genres}")
    return {**response, "cached": False}
@app.get("/trends/yearly")
def get_yearly_trends(
    genre: str = Query(default="All"),
    window: int = Query(default=3, ge=1, le=10),
):
    key = f"trends:{genre}:{window}"

    def calculate_trends():
        selected_genre = None if genre == "All" else genre
        rows = storage.yearly_trends(selected_genre)

        if not rows:
            return {
                "genre": genre,
                "window": window,
                "points": []
            }

        df = pd.DataFrame(rows)

        df["rolling_avg"] = (
            df["avg_rating"].rolling(window, min_periods=1).mean()
        )

        return {
            "genre": genre,
            "window": window,
            "points": df.astype(object).where(pd.notna(df), None).to_dict(
                orient="records"
            )
        }
    return cache.get_or_set(key, calculate_trends)
@app.get("/movies/filter")
def filter_movies(
    genre: str = Query(default="All"),
    year_min: int = Query(default=1900, ge=1800, le=2100),
    year_max: int = Query(default=2026, ge=1800, le=2100),
    min_rating: float = Query(default=0, ge=0, le=10),
    limit: int = Query(default=50, ge=1, le=500),
):
    if year_min > year_max:
        raise HTTPException(
            status_code=422,
            detail="year_min must be less than or equal to year_max"
        )

    key = f"search:{genre}:{year_min}:{year_max}:{min_rating}:{limit}"

    def calculate_filter():
        movies = storage.filter_movies(
            genre, year_min, year_max, min_rating, limit
        )

        return {
            "count": len(movies),
            "movies": movies
        }

    return cache.get_or_set(key, calculate_filter)
    return cache.get_or_set(key, calculate_trends) 

from pydantic import BaseModel, Field

from src.ratings import STALE_CACHE_PATTERNS, add_rating, get_rating_history


class RatingIn(BaseModel):
    movie_id: int
    user_rating: int = Field(..., ge=1, le=10)


@app.post("/ratings")
def post_rating(body: RatingIn):
    try:
        new_avg, num_ratings = add_rating(storage.db_path, body.movie_id, body.user_rating)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))

    patterns = STALE_CACHE_PATTERNS + [f"ratings:{body.movie_id}"]
    cleared = sum(cache.clear_pattern(pattern) for pattern in patterns)

    return {
        "movie_id": body.movie_id,
        "new_avg_rating": new_avg,
        "num_user_ratings": num_ratings,
        "cache_cleared": cleared,
    }


@app.get("/ratings/{movie_id}")
def get_ratings(movie_id: int):
    try:
        get_rating_history(storage.db_path, movie_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))

    def fetch_history():
        return {
            "movie_id": movie_id,
            "ratings": get_rating_history(storage.db_path, movie_id),
        }

    return cache.get_or_set(f"ratings:{movie_id}", fetch_history)