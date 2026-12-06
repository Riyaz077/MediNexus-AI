import sqlite3
import pandas as pd
from sqlalchemy import create_engine


def get_sqlite_engine(db_path: str = "data/medinexus_demo.db"):
    return create_engine(f"sqlite:///{db_path}", future=True)


def persist_datasets_to_sqlite(datasets: dict[str, pd.DataFrame], db_path: str = "data/medinexus_demo.db") -> None:
    conn = sqlite3.connect(db_path)
    try:
        for name, df in datasets.items():
            table_name = (
                name.lower()
                .replace("(", "")
                .replace(")", "")
                .replace("&", "and")
                .replace(" ", "_")
            )
            df.to_sql(table_name, conn, if_exists="replace", index=False)
    finally:
        conn.close()


def list_sqlite_tables(file_bytes: bytes) -> list[str]:
    import tempfile
    import os
    with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        conn = sqlite3.connect(tmp_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        return tables
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def read_sqlite_table(file_bytes: bytes, table_name: str) -> pd.DataFrame:
    import tempfile
    import os
    with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        conn = sqlite3.connect(tmp_path)
        df = pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn)
        conn.close()
        return df
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
