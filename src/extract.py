"""
Script d'extraction - Etape EXTRACT du pipeline ETL
Recupere les donnees depuis 3 sources : TMDB API, CSV, MySQL (XAMPP)
"""

import requests
import pandas as pd
import mysql.connector
from sqlalchemy import create_engine

# ============================================================
# CONFIGURATION - a adapter
# ============================================================
TMDB_API_KEY = "4c9d9d9f1ced3c10ff8d179c129afe22"
CSV_PATH = "../data/tmdb_5000_movies.csv"  

MYSQL_CONFIG = {
    "host": "192.168.56.1",
    "user": "root",
    "password": "",
    "database": "movies_local",
    "ssl_disabled": True
}


# ============================================================
# SOURCE 1 : TMDB API
# ============================================================
def extract_tmdb(nb_pages=2):
    """Recupere les films populaires depuis l'API TMDB."""
    films = []
    for page in range(1, nb_pages + 1):
        url = "https://api.themoviedb.org/3/movie/popular"
        params = {"api_key": TMDB_API_KEY, "language": "fr-FR", "page": page}
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        films.extend(data["results"])
    print(f"[TMDB] {len(films)} films recuperes")
    return pd.DataFrame(films)


# ============================================================
# SOURCE 2 : CSV (Kaggle)
# ============================================================
def extract_csv():
    """Charge le dataset CSV Kaggle."""
    df = pd.read_csv(CSV_PATH)
    print(f"[CSV] {len(df)} lignes chargees")
    return df


# ============================================================
# SOURCE 3 : MySQL (XAMPP sur Windows host)
# ============================================================
def extract_mysql():
    """Recupere les films depuis la table MySQL locale."""
    url = (
        f"mysql+mysqlconnector://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}"
        f"@{MYSQL_CONFIG['host']}/{MYSQL_CONFIG['database']}"
    )
    engine = create_engine(url, connect_args={"ssl_disabled": True})
    df = pd.read_sql("SELECT * FROM films_locaux", engine)
    engine.dispose()
    print(f"[MySQL] {len(df)} lignes recuperees")
    return df


# ============================================================
# TEST RAPIDE
# ============================================================
if __name__ == "__main__":
    print("=== Extraction TMDB ===")
    df_tmdb = extract_tmdb(nb_pages=1)
    print(df_tmdb[["title", "release_date", "vote_average"]].head())

    print("\n=== Extraction CSV ===")
    df_csv = extract_csv()
    print(df_csv.columns.tolist())
    print(df_csv.head())

    print("\n=== Extraction MySQL ===")
    df_mysql = extract_mysql()
    print(df_mysql.head())
