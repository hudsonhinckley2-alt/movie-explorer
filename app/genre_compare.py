"""Member C: Streamlit tab for comparing 2-3 genres."""
import pandas as pd
import requests
import streamlit as st

API_URL = "http://localhost:8000"


def render_genre_compare():
    st.header("Compare genres")
    st.caption("Pick 2 or 3 genres to compare their ratings side by side.")

    try:
        genre_resp = requests.get(f"{API_URL}/genres", timeout=10)
        genre_resp.raise_for_status()
        all_genres = genre_resp.json()["genres"]
    except requests.RequestException as error:
        st.error(f"Could not reach the API. Is `uvicorn main:app` running? ({error})")
        return

    picked = st.multiselect("Genres", all_genres, max_selections=3, key="compare_genres")
    year_min, year_max = st.slider(
        "Release years", min_value=1900, max_value=2026, value=(1990, 2020), key="compare_years"
    )

    if len(picked) < 2:
        st.info("Pick at least 2 genres.")
        return

    params = {"genres": picked, "year_min": year_min, "year_max": year_max}
    try:
        resp = requests.get(f"{API_URL}/genres/compare", params=params, timeout=10)
    except requests.RequestException as error:
        st.error(f"Request failed: {error}")
        return

    if resp.status_code != 200:
        st.error(resp.json().get("detail", "Something went wrong"))
        return

    body = resp.json()
    df = pd.DataFrame(body["genres"])
    if df["count"].sum() == 0:
        st.warning("No movies match these genres in this year range.")
        return

    st.subheader("Average vs. median rating")
    st.bar_chart(df.set_index("genre")[["avg_rating", "median_rating"]], stack=False)

    st.subheader("Number of movies")
    st.bar_chart(df.set_index("genre")[["count"]])

    st.dataframe(
        df.rename(columns={
            "genre": "Genre", "count": "Movies", "avg_rating": "Avg rating",
            "median_rating": "Median rating", "min_rating": "Lowest", "max_rating": "Highest",
        }),
        hide_index=True,
    )
    st.caption("Served from cache" if body.get("cached") else "Fresh from the database")
