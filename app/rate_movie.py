import pandas as pd
import requests
import streamlit as st

API_URL = "http://localhost:8000"


def render_rate_movie():
    st.header("Rate a movie")

    try:
        resp = requests.get(f"{API_URL}/movies", params={"limit": 1000}, timeout=10)
        resp.raise_for_status()
        movies = resp.json()["data"]
    except requests.RequestException as error:
        st.error(f"Could not reach the API: {error}")
        return

    if not movies:
        st.info("No movies loaded yet.")
        return

    by_id = {movie["id"]: movie for movie in movies}
    movie_id = st.selectbox(
        "Movie",
        list(by_id),
        format_func=lambda i: f"{by_id[i]['title']} ({by_id[i]['release_year']})",
        key="rate_movie",
    )
    st.metric("Current rating", by_id[movie_id]["rating"])

    score = st.slider("Your rating", 1, 10, 7, key="rate_score")
    if st.button("Submit rating", key="rate_submit"):
        post = requests.post(
            f"{API_URL}/ratings",
            json={"movie_id": movie_id, "user_rating": score},
            timeout=10,
        )
        if post.status_code == 200:
            out = post.json()
            st.success(
                f"New rating: {out['new_avg_rating']} "
                f"({out['num_user_ratings']} user ratings). "
                f"Cleared {out['cache_cleared']} cached results."
            )
        else:
            st.error(post.json().get("detail", "Something went wrong"))

    hist = requests.get(f"{API_URL}/ratings/{movie_id}", timeout=10)
    if hist.status_code == 200 and hist.json()["ratings"]:
        st.subheader("Rating history")
        st.dataframe(pd.DataFrame(hist.json()["ratings"]), hide_index=True)