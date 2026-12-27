# Zippto Night Owl — Performance Dashboard

Interactive Streamlit dashboard analyzing Zippto Night Owl delivery operations, contribution margin, and the post-launch free-delivery experiment.

## Run Locally

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Or in a newly activated Python environment:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub (`.gitignore` excludes `.venv/`, `__pycache__/`, and `.streamlit/secrets.toml`).
   Ensure `data/processed/delivered_orders_final.csv` and `data/raw/` (`experiment_assignment.csv`, `cost_sheet.json`, `cost_rider_by_hour.csv`, `stores.csv`, `customers.csv`) are included in the repository.
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **Create app**.
3. Select your GitHub repository and branch, and set **Main file path** to `app.py`.
4. Under **Advanced settings**, choose Python **3.11**–**3.13** and click **Deploy**.
