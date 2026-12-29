# 120 Years of Olympic History: Athletes and Results

**Name:** Narin
**Course:** Data Analysis with Python

This project cleans and analyses the Olympic Games data from 1896 to 2016, answers 10 questions with plots and numbers, and shows the results in a Streamlit app.

## Data
Download the two files from [Kaggle](https://www.kaggle.com/datasets/heesoo37/120-years-of-olympic-history-athletes-and-results):
`athlete_events.csv` and `noc_regions.csv`.

## Files
Keep all files in one folder:

- `olympics_analysis_final.ipynb`: the analysis
- `app.py`: the Streamlit app
- `requirements.txt`: the Python packages
- `README.md`: this file
- `athlete_events.csv`, `noc_regions.csv`: the data

## How to run
1. Install the packages: `pip install -r requirements.txt`
2. Open the notebook (`jupyter notebook`), then choose **Restart** and **Run All**. It saves `olympics_clean.csv`, `final_table.csv` and other output files.
3. Start the app: `streamlit run app.py`

## Limits
- One row is one athlete in one event, not one person.
- Many height and weight values were missing.
- The results show associations, not causes.
