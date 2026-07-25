"""
Scheduler - execute le pipeline ETL (load.py) periodiquement
Utilise la librairie 'schedule' (pip3 install schedule)
"""

import time
import schedule
from load import run_pipeline

# ============================================================
# CONFIGURATION
# ============================================================
INTERVAL_MINUTES = 1   # frequence d'execution du pipeline


def job():
    print("\n" + "=" * 60)
    print(f"Lancement du pipeline programme...")
    print("=" * 60)
    try:
        run_pipeline()
    except Exception as e:
        # run_pipeline logue deja l'erreur dans MongoDB, on evite juste
        # que le scheduler plante completement
        print(f"[SCHEDULER] Le run a echoue mais le scheduler continue : {e}")


if __name__ == "__main__":
    print(f"Scheduler demarre - pipeline execute toutes les {INTERVAL_MINUTES} minutes")
    print("Ctrl+C pour arreter\n")

    # premiere execution immediate, puis toutes les X minutes
    job()
    schedule.every(INTERVAL_MINUTES).minutes.do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)
