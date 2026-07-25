"""
Dashboard visuel - Streamlit
Visualise les donnees consolidees dans MongoDB (movies_dw)

Lancement : streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "movies_dw"

st.set_page_config(page_title="Movies Data Warehouse", layout="wide")


@st.cache_resource
def get_db():
    client = MongoClient(MONGO_URI)
    return client[DB_NAME]


db = get_db()

st.title("🎬 Movies Data Warehouse - Dashboard")
st.caption("Pipeline ETL : TMDB API + CSV Kaggle + MySQL -> MongoDB")

# ============================================================
# KPIs en haut
# ============================================================
col1, col2, col3, col4 = st.columns(4)

total_films = db.movies.count_documents({})
last_log = db.pipeline_logs.find_one(sort=[("run_datetime", -1)])

col1.metric("Films dans l'entrepot", total_films)
col2.metric("Dernier run", last_log["status"] if last_log else "N/A")
col3.metric("Records dans le dernier run", last_log["records_processed"] if last_log else 0)
col4.metric("Duree du dernier run", f"{last_log['duration_seconds']:.2f}s" if last_log else "N/A")

st.divider()

# ============================================================
# Ligne 1 : Films par source + Films par decennie
# ============================================================
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Films par source")
    pipeline = [{"$group": {"_id": "$source", "nb_films": {"$sum": 1}}}]
    df_source = pd.DataFrame(list(db.movies.aggregate(pipeline)))
    df_source.columns = ["Source", "Nombre de films"]
    fig = px.pie(df_source, names="Source", values="Nombre de films", hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("Films par decennie")
    pipeline = [
        {"$match": {"release_date": {"$ne": None}}},
        {"$project": {"annee": {"$year": "$release_date"}}},
        {"$project": {"decennie": {"$subtract": ["$annee", {"$mod": ["$annee", 10]}]}}},
        {"$group": {"_id": "$decennie", "nb_films": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    df_decade = pd.DataFrame(list(db.movies.aggregate(pipeline)))
    df_decade.columns = ["Decennie", "Nombre de films"]
    df_decade["Decennie"] = df_decade["Decennie"].astype(int).astype(str) + "s"
    fig = px.bar(df_decade, x="Decennie", y="Nombre de films")
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ============================================================
# Ligne 2 : Note moyenne par genre
# ============================================================
st.subheader("Note moyenne par genre (genres avec au moins 20 films)")
pipeline = [
    {"$unwind": "$genres"},
    {"$group": {
        "_id": "$genres",
        "note_moyenne": {"$avg": "$vote_average"},
        "nb_films": {"$sum": 1}
    }},
    {"$match": {"nb_films": {"$gte": 20}}},
    {"$sort": {"note_moyenne": -1}}
]
df_genre = pd.DataFrame(list(db.movies.aggregate(pipeline)))
df_genre.columns = ["Genre", "Note moyenne", "Nombre de films"]
fig = px.bar(df_genre, x="Genre", y="Note moyenne", color="Nombre de films",
             color_continuous_scale="Blues")
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ============================================================
# Ligne 3 : Top films (pondere par nb de votes si dispo)
# ============================================================
st.subheader("Top 15 films les mieux notes")
df_top = pd.DataFrame(list(
    db.movies.find({}, {"title": 1, "vote_average": 1, "source": 1, "_id": 0})
    .sort("vote_average", -1)
    .limit(15)
))
st.dataframe(df_top, use_container_width=True, hide_index=True)

st.divider()

# ============================================================
# Historique des runs du pipeline
# ============================================================
st.subheader("Historique des executions du pipeline")
df_logs = pd.DataFrame(list(
    db.pipeline_logs.find({}, {"_id": 0}).sort("run_datetime", -1).limit(20)
))
st.dataframe(df_logs, use_container_width=True, hide_index=True)
