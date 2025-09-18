# Microplastics Status & Solutions — Streamlit

This repo hosts a Streamlit app for exploring microplastics data and testing reduction scenarios (cleanup & policy).

## Files
- `streamlit_app.py` — main app
- `requirements.txt` — Python deps
- `data/microplastics_sample.csv` — sample dataset

## How to Run Locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy to Streamlit Community Cloud
1. Push this folder to a new GitHub repository.
2. Go to https://streamlit.io/cloud → "New app".
3. Select your repo and set **Main file path** to `streamlit_app.py`.
4. Deploy. (Optional: Add secrets or enable wide layout.)

## Data Schema
CSV expected columns:
- `date` (YYYY-MM-DD), `country`, `location`, `location_type`, `category`
- `concentration_ug_per_L` (numeric), `est_daily_intake_mg` (numeric)
- `lat`, `lon` (floats), `notes` (text)
You may add extra columns; the app will still work.

## Notes
- Scenario planner combines cleanup and policy reductions multiplicatively.
- The map is shown when `lat` and `lon` exist.
