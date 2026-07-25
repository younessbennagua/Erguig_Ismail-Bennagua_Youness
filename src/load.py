"""
Script de chargement - Etape LOAD du pipeline ETL
Insere les donnees nettoyees dans MongoDB (collection movies_dw)
et logue chaque execution dans la collection pipeline_logs.
"""

from datetime import datetime
from pymongo import MongoClient
from transform import transform_tmdb, transform_csv, transform_mysql, merge_and_clean
from extract import extract_tmdb, extract_csv, extract_mysql

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "movies_dw"
COLLECTION_MOVIES = "movies"
COLLECTION_LOGS = "pipeline_logs"


def log_run(db, status, nb_records, error_msg=None, duration_sec=None):
    """Enregistre le resultat d'une execution du pipeline dans MongoDB."""
    log_entry = {
        "run_datetime": datetime.now(),
        "status": status,           # "success" ou "failed"
        "records_processed": nb_records,
        "duration_seconds": duration_sec,
        "error": error_msg,
    }
    db[COLLECTION_LOGS].insert_one(log_entry)
    print(f"[LOG] Run enregistre : {status} - {nb_records} enregistrements")


def load_movies(db, df_final):
    """Vide puis recharge la collection movies avec les donnees finales."""
    collection = db[COLLECTION_MOVIES]

    # On repart propre a chaque run (simple pour un MVP)
    collection.delete_many({})

    records = df_final.to_dict("records")
    if records:
        collection.insert_many(records)

    print(f"[MONGO] {len(records)} documents inseres dans '{COLLECTION_MOVIES}'")
    return len(records)


def run_pipeline():
    start_time = datetime.now()
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    try:
        print("=== Extraction ===")
        df_tmdb_raw = extract_tmdb(nb_pages=1)
        df_csv_raw = extract_csv()
        df_mysql_raw = extract_mysql()

        print("\n=== Transformation ===")
        df_tmdb = transform_tmdb(df_tmdb_raw)
        df_csv = transform_csv(df_csv_raw)
        df_mysql = transform_mysql(df_mysql_raw)
        df_final = merge_and_clean(df_tmdb, df_csv, df_mysql)

        print("\n=== Chargement ===")
        nb_inserted = load_movies(db, df_final)

        duration = (datetime.now() - start_time).total_seconds()
        log_run(db, status="success", nb_records=nb_inserted, duration_sec=duration)

    except Exception as e:
        duration = (datetime.now() - start_time).total_seconds()
        log_run(db, status="failed", nb_records=0, error_msg=str(e), duration_sec=duration)
        print(f"[ERREUR] Pipeline echoue : {e}")
        raise

    finally:
        client.close()


if __name__ == "__main__":
    run_pipeline()
