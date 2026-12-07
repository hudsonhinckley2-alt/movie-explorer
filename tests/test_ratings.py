import pytest

import main


@pytest.fixture(autouse=True)
def empty_cache(client):
    main.cache.invalidate()


def test_post_rating_updates_average(client, uploaded_movies):
    first = client.post("/ratings", json={"movie_id": 1, "user_rating": 10})
    assert first.status_code == 200
    assert first.json()["num_user_ratings"] == 1
    assert first.json()["new_avg_rating"] == 9.0

    second = client.post("/ratings", json={"movie_id": 1, "user_rating": 4})
    assert second.json()["num_user_ratings"] == 2
    assert second.json()["new_avg_rating"] == 7.33


def test_new_rating_is_saved_in_movies_table(client, uploaded_movies):
    client.post("/ratings", json={"movie_id": 1, "user_rating": 10})
    movie = client.get("/movies", params={"limit": 1}).json()["data"][0]
    assert movie["rating"] == 9.0


def test_post_clears_cache_and_trends_show_new_rating(client, uploaded_movies):
    params = {"genre": "Drama", "window": 3}
    before = client.get("/trends/yearly", params=params).json()
    assert client.get("/trends/yearly", params=params).json()["cached"] is True
    assert before["points"][0]["avg_rating"] == pytest.approx(8.2)

    res = client.post("/ratings", json={"movie_id": 1, "user_rating": 10})
    assert res.json()["cache_cleared"] >= 1

    after = client.get("/trends/yearly", params=params).json()
    assert after["cached"] is False
    assert after["points"][0]["avg_rating"] == pytest.approx(8.7)


def test_unknown_movie_returns_404(client, uploaded_movies):
    assert client.post("/ratings", json={"movie_id": 99999, "user_rating": 5}).status_code == 404
    assert client.get("/ratings/99999").status_code == 404


@pytest.mark.parametrize("bad_rating", [0, 11, -3])
def test_rating_out_of_range_returns_422(client, uploaded_movies, bad_rating):
    res = client.post("/ratings", json={"movie_id": 1, "user_rating": bad_rating})
    assert res.status_code == 422


def test_rating_history_is_cached_and_cleared(client, uploaded_movies):
    client.post("/ratings", json={"movie_id": 1, "user_rating": 7})
    client.post("/ratings", json={"movie_id": 1, "user_rating": 9})

    first = client.get("/ratings/1").json()
    assert first["cached"] is False
    assert [r["user_rating"] for r in first["ratings"]] == [9, 7]
    assert client.get("/ratings/1").json()["cached"] is True

    client.post("/ratings", json={"movie_id": 1, "user_rating": 5})
    third = client.get("/ratings/1").json()
    assert third["cached"] is False
    assert len(third["ratings"]) == 3