"""
Script de transformation - Etape TRANSFORM du pipeline ETL
Standardise les 3 sources (TMDB API, CSV, MySQL) vers un schema commun :
    title, release_date (datetime), genres (liste de str), vote_average (float), source (str)
"""

import json
import pandas as pd
from extract import extract_tmdb, extract_csv, extract_mysql


# ============================================================
# TRANSFORM SOURCE 1 : TMDB API
# ============================================================
def transform_tmdb(df):
    df = df.copy()
    df = df[["title", "release_date", "vote_average"]]

    # genre_ids -> pas de mapping local dispo facilement, on met une liste vide
    # (ameliorable plus tard avec l'endpoint /genre/movie/list de TMDB)
    df["genres"] = [[] for _ in range(len(df))]

    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["vote_average"] = df["vote_average"].astype(float)
    df["source"] = "tmdb_api"
    return df


# ============================================================
# TRANSFORM SOURCE 2 : CSV Kaggle
# ============================================================
def parse_genres_json(genres_str):
    """Transforme '[{"id":28,"name":"Action"}, ...]' en ['Action', ...]"""
    try:
        genres_list = json.loads(genres_str)
        return [g["name"] for g in genres_list]
    except (json.JSONDecodeError, TypeError):
        return []


def transform_csv(df):
    df = df.copy()
    df = df[["title", "release_date", "genres", "vote_average"]]

    df["genres"] = df["genres"].apply(parse_genres_json)
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["vote_average"] = df["vote_average"].astype(float)
    df["source"] = "csv_kaggle"
    return df


# ============================================================
# TRANSFORM SOURCE 3 : MySQL
# ============================================================
def transform_mysql(df):
    df = df.copy()
    df = df.rename(columns={
        "titre": "title",
        "date_sortie": "release_date",
        "genre": "genres",
        "note_locale": "vote_average",
    })
    df = df[["title", "release_date", "genres", "vote_average"]]

    # genre est une simple string ("Drame") -> on la transforme en liste ["Drame"]
    df["genres"] = df["genres"].apply(lambda g: [g] if pd.notna(g) else [])

    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["vote_average"] = df["vote_average"].astype(float)
    df["source"] = "mysql_local"
    return df


# ============================================================
# FUSION + NETTOYAGE FINAL
# ============================================================
def merge_and_clean(df_tmdb, df_csv, df_mysql):
    df_all = pd.concat([df_tmdb, df_csv, df_mysql], ignore_index=True)

    # Nettoyage : titres vides ou dates manquantes
    df_all = df_all.dropna(subset=["title", "release_date"])

    # Deduplication par titre (on garde la 1ere occurrence)
    before = len(df_all)
    df_all = df_all.drop_duplicates(subset=["title"], keep="first")
    after = len(df_all)
    print(f"[CLEAN] {before - after} doublons supprimes ({before} -> {after})")

    return df_all


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("=== Extraction ===")
    df_tmdb_raw = extract_tmdb(nb_pages=1)
    df_csv_raw = extract_csv()
    df_mysql_raw = extract_mysql()

    print("\n=== Transformation ===")
    df_tmdb = transform_tmdb(df_tmdb_raw)
    df_csv = transform_csv(df_csv_raw)
    df_mysql = transform_mysql(df_mysql_raw)

    print("TMDB transforme :")
    print(df_tmdb.head())
    print("\nCSV transforme :")
    print(df_csv.head())
    print("\nMySQL transforme :")
    print(df_mysql.head())

    print("\n=== Fusion + nettoyage ===")
    df_final = merge_and_clean(df_tmdb, df_csv, df_mysql)
    print(df_final.head(10))
    print(f"\nTotal final : {len(df_final)} films")
    print(f"Repartition par source :\n{df_final['source'].value_counts()}")
