# Movie Explorer

DS 3500 final project (Visualization track). Streamlit sends requests to a FastAPI server, which queries SQLite and returns JSON.

## Setup

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    python scripts/load_data.py

## Run

    uvicorn main:app --reload
    streamlit run app/streamlit_app.py

## Test

    python -m pytest

## Features

| Member | Feature | What the user can do | Tests |
| --- | --- | --- | --- |
| Andrew (A) | Movie filtering (`GET /movies/search`) | Filter movies by genre, year range and minimum rating, and view matching movies in a table | `tests/test_filter.py` |
| Andrew (B) | Yearly trends (`GET /trends/yearly`) | View average ratings and movie release counts by year, filter by genre and adjust the rolling average window (1–10) | `tests/test_trends.py` |
| Lam (C) | Genre comparison (`GET /genres`, `GET /genres/compare`) | Pick 2–3 genres and a year range, see avg/median rating and movie count side by side | `tests/test_genres.py` |

| D | User ratings (`POST /ratings`, `GET /ratings/{movie_id}`) | Rate a movie 1–10, see its new average and history | `tests/test_ratings.py` |

## Ratings and cache invalidation

New rating = (original rating + sum of user ratings) / (1 + number of user ratings). After each rating, `POST /ratings` clears `search:*`, `trends:*`, `compare:*`, `movies:*` and `ratings:{movie_id}`, so the next request returns `"cached": false` with fresh data.
