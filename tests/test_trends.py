import pandas as pd
import pytest


def test_rolling_average(client, test_storage):
    df = pd.DataFrame({
        "title": ["A", "B", "C", "D"],
        "release_year": [2020, 2020, 2021, 2022],
        "rating": [6.0, 8.0, 9.0, 8.0],
        "genre": ["Drama", "Drama", "Drama", "Drama"]
    })

    test_storage.save(df)

    response = client.get(
        "/trends/yearly",
        params={"genre": "Drama", "window": 2}
    )

    assert response.status_code == 200

    points = response.json()["points"]

    assert len(points) == 3
    assert points[0]["count"] == 2

    assert points[0]["avg_rating"] == 7.0
    assert points[1]["avg_rating"] == 9.0
    assert points[2]["avg_rating"] == 8.0

    assert points[0]["rolling_avg"] == 7.0
    assert points[1]["rolling_avg"] == 8.0
    assert points[2]["rolling_avg"] == 8.5


def test_trends_cache(client, uploaded_movies):
    params = {"genre": "Drama", "window": 3}

    first = client.get("/trends/yearly", params=params)
    second = client.get("/trends/yearly", params=params)

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["cached"] is False
    assert second.json()["cached"] is True

    assert first.json()["points"] == second.json()["points"]

    different = client.get(
        "/trends/yearly",
        params={"genre": "Drama", "window": 5}
    )

    assert different.json()["cached"] is False


@pytest.mark.parametrize("window", [0, 11])
def test_invalid_window(client, window):
    response = client.get(
        "/trends/yearly",
        params={"window": window}
    )

    assert response.status_code == 422