import streamlit as st

from genre_compare import render_genre_compare
from rate_movie import render_rate_movie

import pandas as pd
import requests
st.title("Movie Explorer")
tab_a, tab_b, tab_c, tab_d = st.tabs(["Filter", "Trends", "Compare genres", "Rate a movie"])

with tab_a:
    st.write("Filter movies: coming soon")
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
    st.write("Rate a movie: coming soon")
