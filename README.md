# Zippto Night Owl
Are late-night orders making or losing money? See [REPORT.md](REPORT.md) (CFO memo first).

- `pipeline.py`: cleaning and the 12 queries (DuckDB SQL)
- `experiment.py`: free delivery vs control, weekly novelty, forecast
- `build.py`: dashboard data and result files
- `app.py`: Streamlit dashboard

Run: `pip install -r requirements.txt && python build.py && python print_experiment.py && streamlit run app.py`
