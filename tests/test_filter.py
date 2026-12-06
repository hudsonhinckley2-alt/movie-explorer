import pandas as pd


def test_filter_movies(client, test_storage):
    test_storage.save(pd.DataFrame([
        {
            "title": "Movie A",
            "release_year": 2020,
            "rating": 9.0,
            "genre": "Drama, Romance"
        },
        {
            "title": "Movie B",
            "release_year": 2021,
            "rating": 6.0,
            "genre": "Drama"
        },
        {
            "title": "Movie C",
            "release_year": 2000,
            "rating": 9.0,
            "genre": "Drama"
        },
        {
            "title": "Movie D",
            "release_year": 2020,
            "rating": 9.0,
            "genre": "Comedy"
        }
    ]))

    response = client.get(
        "/movies/filter",
        params={
            "genre": "Drama",
            "year_min": 2010,
            "year_max": 2025,
            "min_rating": 8
        }
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["movies"][0]["title"] == "Movie A"


def test_invalid_year_range(client):
    response = client.get(
        "/movies/filter",
        params={
            "year_min": 2025,
            "year_max": 2000
        }
    )

    assert response.status_code == 422


def test_filter_cache(client, uploaded_movies):
    first = client.get("/movies/filter")
    second = client.get("/movies/filter")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["cached"] is False
    assert second.json()["cached"] is True