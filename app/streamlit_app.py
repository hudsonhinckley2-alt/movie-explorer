import streamlit as st

from genre_compare import render_genre_compare
from rate_movie import render_rate_movie

import pandas as pd
import requests
st.title("Movie Explorer")
tab_a, tab_b, tab_c, tab_d = st.tabs(["Filter", "Trends", "Compare genres", "Rate a movie"])

with tab_a:
    st.header("Filter Movies")

    try:
        genre_response = requests.get(
            "http://127.0.0.1:8000/genres",
            timeout=10
        )
        genre_response.raise_for_status()

        genres = ["All"] + genre_response.json()["genres"]

        filter_genre = st.selectbox(
            "Select genre",
            genres,
            key="filter_genre"
        )

        year_min, year_max = st.slider(
            "Release year range",
            1900, 2026, (1900, 2026),
            key="filter_year"
        )

        min_rating = st.slider(
            "Minimum rating",
            0.0, 10.0, 0.0, 0.1,
            key="filter_rating"
        )

        limit = st.slider(
            "Maximum results",
            1, 500, 50,
            key="filter_limit"
        )

        response = requests.get(
            "http://127.0.0.1:8000/movies/filter",
            params={
                "genre": filter_genre,
                "year_min": year_min,
                "year_max": year_max,
                "min_rating": min_rating,
                "limit": limit
            },
            timeout=10
        )

        response.raise_for_status()
        result = response.json()

        st.write(f"{result['count']} movies returned")

        if result["movies"]:
            st.dataframe(
                pd.DataFrame(result["movies"]),
                hide_index=True
            )
        else:
            st.info("No matching movies found.")

        st.write("Cache hit:", result["cached"])

    except requests.RequestException:
        st.error("Failed to retrieve movies.")
with tab_b:
    st.header("Yearly Movie Trends")

    genre = st.selectbox(
        "Select genre",
        ["All", "Action", "Comedy", "Drama"]
    )

    window = st.slider("Rolling average window", 1, 10, 3)

    response = requests.get(
        "http://127.0.0.1:8000/trends/yearly",
        params={"genre": genre, "window": window}
    )

    if response.status_code == 200:
        result = response.json()
        df = pd.DataFrame(result["points"])

        if not df.empty:
            st.subheader("Average Rating by Year")

            st.line_chart(
                df.set_index("year")[["avg_rating", "rolling_avg"]]
            )

            st.subheader("Number of Movies Released per Year")

            st.bar_chart(
                df.set_index("year")["count"]
            )

            st.write("Cache hit:", result["cached"])

        else:
            st.info("No movies found.")

    else:
        st.error("Failed to retrieve yearly trends.")
with tab_c:
    render_genre_compare()
with tab_d:
    render_rate_movie()