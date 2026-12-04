# Movie Explorer

DS 3500 final project (Visualization track). Streamlit sends requests to a FastAPI server, which queries SQLite and returns JSON.

## Setup

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    python scripts/load_data.py

## Run

    uvicorn main:app --reload
    streamlit run app/streamlit_app.py

## Test

    python -m pytest
