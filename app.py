"""Streamlit app for the Olympic history project.

Run the notebook first (it saves the csv files), then: streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="120 Years of Olympic History", layout="wide")


@st.cache_data
def load_data():
    """Read the two files saved by the notebook."""
    df = pd.read_csv("olympics_clean.csv")
    final_table = pd.read_csv("final_table.csv", index_col="variable")
    return df, final_table


def bar(data, x, y, title, labels, horizontal=False):
    """Draw a labelled bar chart."""
    fig = px.bar(data, x=x, y=y, title=title, labels=labels, orientation="h" if horizontal else "v")
    if horizontal:
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig)


try:
    df, final_table = load_data()
except FileNotFoundError:
    st.error("olympics_clean.csv or final_table.csv was not found. Run the notebook first, "
             "and keep the files in the same folder as app.py.")
    st.stop()

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")
seasons = st.sidebar.multiselect("Season", sorted(df["season"].unique()), default=sorted(df["season"].unique()))
first_year, last_year = int(df["year"].min()), int(df["year"].max())
years = st.sidebar.slider("Years", first_year, last_year, (first_year, last_year))
sexes = st.sidebar.multiselect("Sex", sorted(df["sex"].unique()), default=sorted(df["sex"].unique()))
sports = st.sidebar.multiselect("Sport (empty means all sports)", sorted(df["sport"].unique()))

data = df[df["season"].isin(seasons) & df["year"].between(*years) & df["sex"].isin(sexes)]
if sports:
    data = data[data["sport"].isin(sports)]

st.title("120 Years of Olympic History: Athletes and Results")

if data.empty:
    st.warning("No data for these filters. Please choose more options in the sidebar.")
    st.stop()

# rows where age, height and weight are all real (not filled)
real = data[(data["age_missing"] == 0) & (data["height_missing"] == 0) & (data["weight_missing"] == 0)]
# team medals are counted once
medals = data[data["has_medal"] == 1].drop_duplicates(subset=["year", "season", "event", "region", "medal"])

overview, quality, questions, table = st.tabs(["Overview", "Data quality", "Questions", "Final table"])

with overview:
    st.write("Entries:", len(data))
    st.write("Athletes:", data["id"].nunique())
    st.write("Countries:", data["region"].nunique())
    st.write("Sports:", data["sport"].nunique())
    st.caption("One row is one athlete in one event of one Games.")
    st.dataframe(data.head(100))

with quality:
    missing = data[["age_missing", "height_missing", "weight_missing"]].mean().mul(100).round(2).reset_index()
    missing.columns = ["column", "percent"]
    missing["column"] = missing["column"].str.replace("_missing", "")
    bar(missing, "column", "percent", "Values that were missing before filling",
        {"column": "Column", "percent": "Missing (%)"})
    st.write("These values were filled with the median of the same sex and sport.")

with questions:
    question = st.selectbox("Choose a question", [
        "Q1. How did the number of athletes change?",
        "Q2. How did the share of women change?",
        "Q3. Which countries won the most medals?",
        "Q4. Are medalists different in age, height and weight?",
        "Q5. How are height and weight related?",
        "Q6. Which sports have the tallest athletes?",
        "Q7. Which athletes won the most medals?",
        "Q8. Does the age group change the chance of a medal?",
        "Q9. Do men and women have a different medal rate?",
        "Q10. Which countries win the most medals per athlete?",
    ])
    number = question.split(".")[0]
    no_data = "Not enough data for this question with these filters."

    if number == "Q1":
        counts = data.groupby(["year", "season"])["id"].nunique().reset_index(name="athletes")
        st.plotly_chart(px.line(counts, x="year", y="athletes", color="season", markers=True,
                                title="Athletes in each Games",
                                labels={"year": "Year", "athletes": "Number of athletes"}))
        top = counts.loc[counts["athletes"].idxmax()]
        st.write(f"The highest number was {top['athletes']:,} ({top['season']} {top['year']}).")

    elif number == "Q2":
        unique = data.drop_duplicates(subset=["id", "year", "season"])
        women = ((1 - unique.groupby(["year", "season"])["sex_male"].mean()) * 100).reset_index(name="women")
        st.plotly_chart(px.line(women, x="year", y="women", color="season", markers=True,
                                title="Share of women", labels={"year": "Year", "women": "Women (%)"}))
        st.write(f"The share of women was between {women['women'].min():.1f}% and {women['women'].max():.1f}%.")

    elif number in ["Q3", "Q10"] and medals.empty:
        st.info(no_data)

    elif number == "Q3":
        top = medals["region"].value_counts().head(10).reset_index()
        top.columns = ["region", "medals"]
        bar(top, "medals", "region", "Top 10 countries by medals",
            {"medals": "Number of medals", "region": "Country"}, horizontal=True)
        st.write(f"{top.loc[0, 'region']} won the most medals ({top.loc[0, 'medals']:,}).")

    elif number in ["Q4", "Q5", "Q6"] and len(real) < 2:
        st.info(no_data)

    elif number == "Q4":
        column = st.radio("Variable", ["age", "height", "weight"], horizontal=True)
        plot_data = real.assign(group=real["has_medal"].map({0: "No medal", 1: "Medal"}))
        st.plotly_chart(px.box(plot_data, x="group", y=column, title=f"{column.title()} of medalists and others",
                               labels={"group": "", column: column.title()}))
        st.write("Mean values:")
        st.dataframe(plot_data.groupby("group")[["age", "height", "weight"]].mean().round(2))

    elif number == "Q5":
        sample = real.sample(min(5000, len(real)), random_state=42)
        st.plotly_chart(px.scatter(sample, x="height", y="weight", color="sex", opacity=0.4,
                                   title="Height and weight (up to 5,000 rows)",
                                   labels={"height": "Height (cm)", "weight": "Weight (kg)"}))
        st.write(f"Pearson correlation: {real['height'].corr(real['weight']):.2f}")

    elif number == "Q6":
        heights = real.groupby("sport")["height"].agg(["median", "count"])
        heights = heights[heights["count"] >= 300].nlargest(10, "median").reset_index()
        if heights.empty:
            st.info(no_data)
        else:
            bar(heights, "median", "sport", "Median height in the tallest sports (300+ rows)",
                {"median": "Median height (cm)", "sport": "Sport"}, horizontal=True)
            st.write(f"The tallest sport here is {heights.loc[0, 'sport']}.")

    elif number == "Q7":
        winners = data[data["has_medal"] == 1].groupby(["id", "name"]).size().nlargest(10).reset_index(name="medals")
        if winners.empty:
            st.info(no_data)
        else:
            bar(winners, "medals", "name", "Athletes with the most medals",
                {"medals": "Number of medals", "name": "Athlete"}, horizontal=True)
            st.write(f"{winners.loc[0, 'name']} won the most medals ({winners.loc[0, 'medals']}).")

    elif number == "Q8":
        ages = data[data["age_missing"] == 0]
        order = ["18 or less", "19-25", "26-30", "31-35", "36-40", "over 40"]
        rate = (ages.groupby("age_group")["has_medal"].mean() * 100).reindex(order).dropna().reset_index()
        if rate.empty:
            st.info(no_data)
        else:
            bar(rate, "age_group", "has_medal", "Medal rate by age group",
                {"age_group": "Age group", "has_medal": "Entries with a medal (%)"})
            best = rate.loc[rate["has_medal"].idxmax()]
            st.write(f"The highest medal rate is in the group {best['age_group']} ({best['has_medal']:.2f}%).")

    elif number == "Q9":
        rate = (data.groupby("sex")["has_medal"].mean() * 100).reset_index()
        bar(rate, "sex", "has_medal", "Medal rate by sex",
            {"sex": "Sex", "has_medal": "Entries with a medal (%)"})
        st.dataframe(rate.round(2), hide_index=True)

    else:
        efficiency = pd.DataFrame({"athletes": data.groupby("region")["id"].nunique(),
                                   "medals": medals["region"].value_counts()}).fillna(0)
        efficiency = efficiency[efficiency["athletes"] >= 1000]
        if efficiency.empty:
            st.info("No country has at least 1,000 athletes with these filters.")
        else:
            efficiency["medals_per_athlete"] = (efficiency["medals"] / efficiency["athletes"]).round(3)
            top = efficiency.nlargest(10, "medals_per_athlete").rename_axis("region").reset_index()
            bar(top, "medals_per_athlete", "region", "Medals per athlete",
                {"medals_per_athlete": "Medals per athlete", "region": "Country"}, horizontal=True)
            st.write(f"{top.loc[0, 'region']} has the most medals per athlete.")

with table:
    st.write("This table describes the whole dataset, so the filters do not change it.")
    st.dataframe(final_table.astype(str))
