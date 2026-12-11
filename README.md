# Movie Explorer

DS 3500 Final Project — Visualization Track

## Application Description

Movie Explorer is an interactive application that allows users to explore
movie ratings, release trends, and differences between movie genres.

Users can filter movies, visualize yearly rating trends, compare genres,
and submit their own movie ratings.

The application uses Streamlit for the frontend, FastAPI for the REST API,
SQLite for persistent data storage, pandas for data analysis, and fakeredis
for response caching.

## Setup

Clone the repository:

```bash
git clone https://github.com/hudsonhinckley2-alt/movie-explorer.git
cd movie-explorer
```

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows, activate the environment with:

```bash
venv\Scripts\activate
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Initialize the local SQLite database:

```bash
python scripts/load_data.py
```

This loads the bundled sample dataset into `data/movies.db`
and initializes the ratings table.

## Dataset

### Sample Dataset

The repository includes `fixtures/sample_movies.csv`, which
can be used to run and test the application without downloading
any external data.

The required dataset columns are:

| Column | Description |
| --- | --- |
| title | Movie title |
| release_year | Movie release year |
| rating | Movie rating on a 0–10 scale |
| genre | Movie genre |

### Larger Cleaned IMDb Dataset

For more meaningful visualizations, users can download the
IMDb Extensive Dataset from Kaggle:

https://www.kaggle.com/datasets/simhyunsu/imdbextensivedataset

Download and extract the dataset, then locate the movie CSV file.

The original dataset must be converted into the four-column
format required by the application:

| Original column | Application column |
| --- | --- |
| title | title |
| year | release_year |
| avg_vote | rating |
| genre | genre |

The following Python code prepares a compatible dataset.
Change the input filename if necessary.

```python
import pandas as pd

df = pd.read_csv("IMDb movies.csv", low_memory=False)

df = df[["title", "year", "avg_vote", "genre"]]

df = df.rename(columns={
    "year": "release_year",
    "avg_vote": "rating"
})

df["release_year"] = pd.to_numeric(
    df["release_year"], errors="coerce"
)

df["rating"] = pd.to_numeric(
    df["rating"], errors="coerce"
)

df = df.dropna()
df = df[df["rating"].between(0, 10)]
df["release_year"] = df["release_year"].astype(int)

df["genre"] = df["genre"].str.split(",").str[0].str.strip()

df.to_csv("imdb_cleaned.csv", index=False)
```

For compatibility with single-genre filtering, this preprocessing
example retains only the first listed genre of each movie.

After starting the FastAPI server:

1. Open http://127.0.0.1:8000/docs.
2. Expand `POST /upload`.
3. Click "Try it out".
4. Select `imdb_cleaned.csv`.
5. Click "Execute".
6. Confirm that the server returns HTTP status 200.

Uploading a CSV replaces the movie records in the local database
and invalidates cached responses. Use a fresh local database when
switching datasets to avoid retaining ratings associated with old
movie IDs.

The application does not require external model files, API keys,
or a separate Redis server.

The larger dataset integration is also tracked in Pull Request #7.

## Run the Application

Run the backend and frontend in two separate terminals.

### Terminal 1: FastAPI Backend
(on the first terminal:)
```bash
source venv/bin/activate
uvicorn main:app --reload
```

API server:
http://127.0.0.1:8000

Interactive API documentation:
http://127.0.0.1:8000/docs

### Terminal 2: Streamlit Frontend
(open a second terminal and, on the second terminal:)
```bash
source venv/bin/activate
streamlit run app/streamlit_app.py
```

Application:
http://localhost:8501

Keep both terminals running while using the application.

## Features and Individual Contributions

| Member | Feature | API Endpoint | Test File |
| --- | --- | --- | --- |
| Andrew (A) | Movie filtering and detail table | GET /movies/filter | tests/test_filter.py |
| Andrew (B) | Yearly trends and shared caching | GET /trends/yearly | tests/test_trends.py |
| Lam (C) | Genre comparison | GET /genres, GET /genres/compare | tests/test_genres.py |
| Soren (D) | User ratings and cache invalidation | POST /ratings, GET /ratings/{movie_id} | tests/test_ratings.py |
| Hudson | Shared project setup and dataset integration | Project infrastructure | Existing API integration tests |

### Shared Project Setup (Hudson)

- Established the shared repository using the MP3 movie API.
- Created the initial project structure.
- Implemented the database loading script.
- Initialized the ratings table.
- Created the Streamlit application structure.
- Worked on larger IMDb dataset integration.

Branches:

- `setup/project-structure`
- `data/imdb-dataset`

Pull Requests:
[#1](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/1),
[#7](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/7)

## Shared Caching

The application uses fakeredis to cache API responses for
90 seconds.

The shared `get_or_set()` helper in `src/cache.py` allows
endpoints to reuse previously calculated results instead of
repeating database queries and calculations.

Cache keys include request parameters so that different
requests are cached independently.

| Feature | Cache Key |
| --- | --- |
| Movie retrieval | `movies:limit:{limit}` |
| Movie filtering | `search:{genre}:{year_min}:{year_max}:{min_rating}:{limit}` |
| Yearly trends | `trends:{genre}:{window}` |
| Genre list | `genres:all` |
| Genre comparison | `compare:*` |
| Rating history | `ratings:{movie_id}` |

For feature endpoints that report cache status:

- `"cached": false` indicates a cache miss.
- `"cached": true` indicates a cache hit.

To demonstrate caching, select a genre and rolling average
window in the Trends tab, change the window, and then return
to the original selection within 90 seconds.

## Ratings and Cache Invalidation

The updated movie rating is calculated as:

New rating = (original rating + sum of user ratings) /
(1 + number of user ratings)

After each rating submission, the application invalidates
the following cache entries:

- `search:*`
- `trends:*`
- `compare:*`
- `movies:*`
- `ratings:{movie_id}`

This ensures that subsequent requests retrieve updated movie
ratings instead of outdated cached results.

Uploading or processing movie data also invalidates the cache.

## Testing

Run the complete automated test suite from the project root:

```bash
python -m pytest -v
```

Run individual feature tests:

```bash
python -m pytest tests/test_filter.py -v
python -m pytest tests/test_trends.py -v
python -m pytest tests/test_genres.py -v
python -m pytest tests/test_ratings.py -v
```

Run the original API integration tests:

```bash
python -m pytest tests/test_api.py -v
```

The tests use temporary SQLite databases and FastAPI TestClient
fixtures to verify functionality without modifying the main
application database.

The test suite covers:

- SQL filtering and aggregation
- Rolling average calculations
- Genre comparison
- User rating submission and persistence
- API input validation
- Cache hits and misses
- Cache invalidation
- Database persistence


### Part A — Movie Filtering (Andrew)

Implemented movie filtering based on genre, release year range,
minimum rating, and result limit.

- Parameterized SQL queries for filtering movies.
- FastAPI endpoint with input validation.
- Streamlit filters and movie detail table.
- Cached responses based on all filter parameters.

Test cases:

- `test_filter_movies`: Verifies movie filtering results.
- `test_invalid_year_range`: Verifies that an invalid year range
  returns an error.
- `test_filter_cache`: Verifies caching behavior for repeated requests.

Branch: `feature/filter-movies`

Pull Request:
[#5](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/5)

### Part B — Yearly Trends and Shared Caching (Andrew)

Implemented interactive visualizations for yearly movie ratings
and release counts, along with a shared caching helper.

- SQL aggregation using average ratings and movie counts by year.
- Genre-based filtering.
- Configurable rolling average window from 1 to 10.
- Line chart for yearly ratings and rolling averages.
- Bar chart for yearly movie release counts.
- Shared `get_or_set()` caching helper using fakeredis.
- Cache keys based on genre and rolling average window.

The rolling average is calculated using pandas' built-in
`rolling().mean()` function to smooth short-term fluctuations
and help users identify long-term trends.

Test cases:

- `test_rolling_average`: Verifies yearly aggregation and rolling
  average calculations using a small controlled dataset.
- `test_trends_cache`: Verifies cache hits, cache misses, and
  separate cache entries for different parameters.
- `test_invalid_window`: Verifies that windows outside the
  supported range of 1–10 return an error.

Branch: `feature/trend-chart`

Pull Request:
[#3](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/3)

### Part C — Genre Comparison (Lam)

Implemented side-by-side comparisons of two or three movie genres.

- Dynamic genre list.
- Optional release year filtering.
- Average rating, median rating, and movie count comparisons.
- Support for movies containing multiple genres.
- Interactive comparison charts and summary statistics.
- Order-independent caching for genre comparisons.

Test cases:

- `test_split_genres_handles_multi_genre_strings`
- `test_list_genres`
- `test_compare_two_genres`
- `test_compare_with_year_filter`
- `test_movie_with_several_genres_counts_for_each`
- `test_compare_rejects_bad_requests`
- `test_compare_is_cached_and_order_does_not_matter`

Branch: `feature/genre-compare`

Pull Requests:
[#2](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/2),
[#6](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/6)

### Part D — User Ratings (Soren)

Implemented functionality that allows users to submit movie
ratings and view rating history.

- Movie rating submission on a 1–10 scale.
- Persistent storage of user ratings in SQLite.
- Recalculation of average movie ratings.
- Rating history retrieval.
- Cache invalidation after rating updates.
- Input validation and unknown movie handling.

Test cases:

- `test_post_rating_updates_average`
- `test_new_rating_is_saved_in_movies_table`
- `test_post_clears_cache_and_trends_show_new_rating`
- `test_unknown_movie_returns_404`
- `test_rating_out_of_range_returns_422`
- `test_rating_history_is_cached_and_cleared`

Branch: `feature/add-rating`

Pull Request:
[#4](https://github.com/hudsonhinckley2-alt/movie-explorer/pull/4)



## Collaboration and Version Control

The team used GitHub feature branches and pull requests to
develop and integrate individual contributions.

| Branch | Contributor | Pull Request |
| --- | --- | --- |
| setup/project-structure | Hudson | #1 |
| feature/filter-movies | Andrew | #5 |
| feature/trend-chart | Andrew | #3 |
| feature/genre-compare | Lam | #2 |
| fix/genre-compare-years | Lam | #6 |
| feature/add-rating | Soren | #4 |
| data/imdb-dataset | Hudson | #7 |

Individual commits, branch changes, pull request discussions,
and available reviews can be found in the repository history.

All four application feature branches have been merged into
the main branch. The IMDb dataset integration PR is tracked
separately.

Repository history:

- Commits: https://github.com/hudsonhinckley2-alt/movie-explorer/commits/main/
- Pull requests: https://github.com/hudsonhinckley2-alt/movie-explorer/pulls?q=is%3Apr
- Branches: https://github.com/hudsonhinckley2-alt/movie-explorer/branches

## Limitations

- The dataset may not represent every movie ever released, so the chart might be bias.
- Larger rolling average windows may hide important short-term
  changes.
- Years with different movie counts receive equal weight in
  the rolling average calculation.
