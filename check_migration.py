import sqlite3
import pymysql

SQLITE_DB = "database/neurocare.db"

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": input("Enter MySQL password: "),
    "database": "neurocare",
}

TABLES = [
    "roles",
    "users",
    "doctors",
    "patients",
    "mri_images",
    "clinical_data",
    "predictions",
    "reports",
    "feedback",
    "education_articles",
    "activity_logs",
    "notifications",
    "settings",
]

sqlite_conn = sqlite3.connect(SQLITE_DB)
mysql_conn = pymysql.connect(**MYSQL_CONFIG)

sqlite_cur = sqlite_conn.cursor()
mysql_cur = mysql_conn.cursor()

print("\nID CONFLICT CHECK")
print("=================")

for table in TABLES:
    sqlite_cur.execute(f"SELECT id FROM {table}")
    sqlite_ids = {row[0] for row in sqlite_cur.fetchall()}

    mysql_cur.execute(f"SELECT id FROM {table}")
    mysql_ids = {row[0] for row in mysql_cur.fetchall()}

    common = sqlite_ids & mysql_ids

    print(
        f"{table:20} "
        f"SQLite={len(sqlite_ids):4}  "
        f"MySQL={len(mysql_ids):4}  "
        f"Common IDs={len(common):4}"
    )

sqlite_conn.close()
mysql_conn.close()