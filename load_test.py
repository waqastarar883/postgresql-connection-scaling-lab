import psycopg2
import threading
import time

DB_CONFIG = {
    "host": "localhost",
    "database": "poollab",
    "user": "labuser",
    "password": "labuser",
    "port": 6432 ## Change to 5432 to test direct crash
}

def worker():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        while True:
            cur.execute("SELECT pg_sleep(0.05);")
            cur.fetchone()

    except Exception as e:
        print(e)

threads = []

for i in range(2000):
    t = threading.Thread(target=worker)
    t.start()
    threads.append(t)
    time.sleep(0.01)

for t in threads:
    t.join()