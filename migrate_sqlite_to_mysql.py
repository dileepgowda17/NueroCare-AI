import sqlite3
import pymysql

SQLITE_DB = "database/neurocare.db"

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": input("Enter MySQL password: "),
    "database": "neurocare",
}

# Parent tables must come before dependent tables.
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


def get_columns(cursor, table):
    cursor.execute(f"PRAGMA table_info({table})")
    return [row[1] for row in cursor.fetchall()]


sqlite_conn = sqlite3.connect(SQLITE_DB)
mysql_conn = pymysql.connect(**MYSQL_CONFIG)

sqlite_cur = sqlite_conn.cursor()
mysql_cur = mysql_conn.cursor()

print("\nSAFE SQLITE → MYSQL MIGRATION")
print("==============================")

inserted = 0
skipped = 0
conflicts = 0

try:
    for table in TABLES:
        print(f"\nProcessing: {table}")

        columns = get_columns(sqlite_cur, table)
        column_list = ", ".join(f"`{col}`" for col in columns)
        placeholders = ", ".join(["%s"] * len(columns))

        sqlite_cur.execute(f"SELECT {column_list} FROM {table}")
        sqlite_rows = sqlite_cur.fetchall()

        mysql_cur.execute(f"SELECT {column_list} FROM {table}")
        mysql_rows = mysql_cur.fetchall()

        mysql_by_id = {row[0]: row for row in mysql_rows}

        table_inserted = 0
        table_skipped = 0
        table_conflicts = 0

        for sqlite_row in sqlite_rows:
            record_id = sqlite_row[0]

            if record_id not in mysql_by_id:
                sql = f"""
                    INSERT INTO {table} ({column_list})
                    VALUES ({placeholders})
                """
                mysql_cur.execute(sql, sqlite_row)
                table_inserted += 1
                inserted += 1

            else:
                mysql_row = mysql_by_id[record_id]

                if sqlite_row == mysql_row:
                    table_skipped += 1
                    skipped += 1
                else:
                    table_conflicts += 1
                    conflicts += 1
                    print(
                        f"  CONFLICT: {table} ID={record_id}"
                    )

        print(
            f"  Inserted: {table_inserted}, "
            f"Skipped: {table_skipped}, "
            f"Conflicts: {table_conflicts}"
        )

    mysql_conn.commit()

    print("\n==============================")
    print("MIGRATION CHECK COMPLETE")
    print("==============================")
    print(f"Total inserted : {inserted}")
    print(f"Total skipped  : {skipped}")
    print(f"Total conflicts: {conflicts}")
    print("==============================")

except Exception as e:
    mysql_conn.rollback()
    print("\nMIGRATION FAILED")
    print("================")
    print(type(e).__name__, ":", e)
    print("No changes from this migration were committed.")

finally:
    sqlite_conn.close()
    mysql_conn.close()