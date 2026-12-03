import streamlit as st

st.title("Movie Explorer")
tab_a, tab_b, tab_c, tab_d = st.tabs(["Filter", "Trends", "Compare genres", "Rate a movie"])

with tab_a:
    st.write("Filter movies: coming soon")
with tab_b:
    st.write("Trend chart: coming soon")
with tab_c:
    st.write("Genre comparison: coming soon")
with tab_d:
    st.write("Rate a movie: coming soon")
