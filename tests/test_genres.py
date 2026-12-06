"""Tests for Member C's feature: genre list and genre comparison."""
import pandas as pd
import pytest

import main
from src.genres import split_genres


def test_split_genres_handles_multi_genre_strings():
    assert split_genres("Drama, Romance") == ["Drama", "Romance"]
    assert split_genres("Comedy") == ["Comedy"]
    assert split_genres(None) == []


def test_list_genres(client, uploaded_movies):
    response = client.get("/genres")
    assert response.status_code == 200
    assert response.json()["genres"] == ["Action", "Comedy", "Drama"]


def test_compare_two_genres(client, uploaded_movies):
    response = client.get("/genres/compare", params={"genres": ["Drama", "Comedy"]})
    assert response.status_code == 200
    rows = {row["genre"]: row for row in response.json()["genres"]}

    assert set(rows) == {"Drama", "Comedy"}
    assert rows["Drama"]["count"] == 9
    assert rows["Comedy"]["count"] == 5
    assert rows["Comedy"]["max_rating"] == 8.5


def test_compare_with_year_filter(client, uploaded_movies):
    response = client.get(
        "/genres/compare",
        params={"genres": ["Drama", "Comedy"], "year_min": 2020, "year_max": 2021},
    )
    assert response.status_code == 200
    rows = {row["genre"]: row for row in response.json()["genres"]}
    assert rows["Drama"]["count"] == 3   # Movies A, G, K
    assert rows["Comedy"]["count"] == 3  # Movies B, B, F


def test_movie_with_several_genres_counts_for_each(client, test_storage):
    test_storage.save(pd.DataFrame([
        {"title": "X", "release_year": 2000, "rating": 8.0, "genre": "Drama, Romance"},
        {"title": "Y", "release_year": 2001, "rating": 6.0, "genre": "Romance"},
        {"title": "Z", "release_year": 2002, "rating": 7.0, "genre": "Comedy"},
    ]))
    response = client.get("/genres/compare", params={"genres": ["Drama", "Romance"]})
    assert response.status_code == 200
    rows = {row["genre"]: row for row in response.json()["genres"]}
    assert rows["Drama"]["count"] == 1
    assert rows["Romance"]["count"] == 2
    assert rows["Romance"]["avg_rating"] == 7.0


@pytest.mark.parametrize("params", [
    {"genres": ["Drama"]},                                    # only one genre
    {"genres": ["Drama", "Comedy", "Action", "Horror"]},      # too many
    {"genres": ["Drama", "Drama"]},                           # same genre twice
    {"genres": ["Drama", "Western"]},                         # unknown genre
    {"genres": ["Drama", "Comedy"], "year_min": 2024, "year_max": 2020},
])
def test_compare_rejects_bad_requests(client, uploaded_movies, params):
    response = client.get("/genres/compare", params=params)
    assert response.status_code == 400


def test_compare_is_cached_and_order_does_not_matter(client, uploaded_movies):
    first = client.get("/genres/compare", params={"genres": ["Drama", "Comedy"]})
    second = client.get("/genres/compare", params={"genres": ["Comedy", "Drama"]})
    assert first.json()["cached"] is False
    assert second.json()["cached"] is True

    # Uploading new data clears the cache, so the next call is fresh
    main.cache.invalidate()
    third = client.get("/genres/compare", params={"genres": ["Drama", "Comedy"]})
    assert third.json()["cached"] is False
