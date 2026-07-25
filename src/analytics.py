"""
Script d'analytics - Requetes d'agregation sur movies_dw.movies
Illustre l'exploitation du data warehouse MongoDB pour l'analytique
"""

from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "movies_dw"


def get_db():
    client = MongoClient(MONGO_URI)
    return client[DB_NAME]


# ============================================================
# 1. Nombre de films par source
# ============================================================
def films_par_source(db):
    pipeline = [
        {"$group": {"_id": "$source", "nb_films": {"$sum": 1}}},
        {"$sort": {"nb_films": -1}}
    ]
    return list(db.movies.aggregate(pipeline))


# ============================================================
# 2. Note moyenne par genre (necessite $unwind car genres est une liste)
# ============================================================
def note_moyenne_par_genre(db):
    pipeline = [
        {"$unwind": "$genres"},
        {"$group": {
            "_id": "$genres",
            "note_moyenne": {"$avg": "$vote_average"},
            "nb_films": {"$sum": 1}
        }},
        {"$sort": {"note_moyenne": -1}},
        {"$limit": 10}
    ]
    return list(db.movies.aggregate(pipeline))


# ============================================================
# 3. Nombre de films par decennie
# ============================================================
def films_par_decennie(db):
    pipeline = [
        {"$match": {"release_date": {"$ne": None}}},
        {"$project": {
            "annee": {"$year": "$release_date"}
        }},
        {"$project": {
            "decennie": {
                "$subtract": ["$annee", {"$mod": ["$annee", 10]}]
            }
        }},
        {"$group": {"_id": "$decennie", "nb_films": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    return list(db.movies.aggregate(pipeline))


# ============================================================
# 4. Top 10 films les mieux notes
# ============================================================
def top_films(db, n=10):
    return list(
        db.movies.find({}, {"title": 1, "vote_average": 1, "source": 1, "_id": 0})
        .sort("vote_average", -1)
        .limit(n)
    )


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    db = get_db()

    print("=== Films par source ===")
    for r in films_par_source(db):
        print(f"  {r['_id']:<15} {r['nb_films']} films")

    print("\n=== Note moyenne par genre (top 10) ===")
    for r in note_moyenne_par_genre(db):
        print(f"  {r['_id']:<20} {r['note_moyenne']:.2f} ({r['nb_films']} films)")

    print("\n=== Films par decennie ===")
    for r in films_par_decennie(db):
        print(f"  {int(r['_id'])}s : {r['nb_films']} films")

    print("\n=== Top 10 films les mieux notes ===")
    for r in top_films(db):
        print(f"  {r['vote_average']:.1f}  {r['title']} ({r['source']})")
