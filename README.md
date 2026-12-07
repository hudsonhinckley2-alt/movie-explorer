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
| Lam (C) | Genre comparison (`GET /genres`, `GET /genres/compare`) | Pick 2–3 genres and a year range, see avg/median rating and movie count side by side | `tests/test_genres.py` |

| D | User ratings (`POST /ratings`, `GET /ratings/{movie_id}`) | Rate a movie 1–10, see its new average and history | `tests/test_ratings.py` |

## Ratings and cache invalidation

New rating = (original rating + sum of user ratings) / (1 + number of user ratings). After each rating, `POST /ratings` clears `search:*`, `trends:*`, `compare:*`, `movies:*` and `ratings:{movie_id}`, so the next request returns `"cached": false` with fresh data.
