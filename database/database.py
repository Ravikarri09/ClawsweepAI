# database/database.py

import sqlite3
from config import DATABASE_PATH


class Database:

    def __init__(self):
        DATABASE_PATH.parent.mkdir(exist_ok=True)

        self.connection = sqlite3.connect(DATABASE_PATH)
        self.connection.row_factory = sqlite3.Row
        self.cursor = self.connection.cursor()

        self.create_table()

    def create_table(self):

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS screenshots(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            filename TEXT NOT NULL,

            filepath TEXT UNIQUE NOT NULL,

            created_at TEXT NOT NULL,

            ocr_text TEXT,

            category TEXT DEFAULT 'Uncategorized',

            status TEXT DEFAULT 'PENDING',

            last_prompted TEXT,

            created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
        """)

        self.connection.commit()

    def screenshot_exists(self, filepath):

        self.cursor.execute(
            "SELECT id FROM screenshots WHERE filepath=?",
            (filepath,)
        )

        return self.cursor.fetchone() is not None

    def get_screenshot(self, filepath):

        self.cursor.execute("""
            SELECT *
            FROM screenshots
            WHERE filepath=?
        """, (filepath,))

        return self.cursor.fetchone()

    def insert_screenshot(
        self,
        filename,
        filepath,
        created_at,
        ocr_text="",
        category="Uncategorized"
    ):

        self.cursor.execute("""
        INSERT INTO screenshots(

            filename,
            filepath,
            created_at,
            ocr_text,
            category

        )

        VALUES(?,?,?,?,?)

        """, (

            filename,
            filepath,
            created_at,
            ocr_text,
            category

        ))

        self.connection.commit()

    def update_ocr_and_category(
        self,
        filepath,
        ocr_text,
        category
    ):

        self.cursor.execute("""
        UPDATE screenshots

        SET

            ocr_text=?,
            category=?

        WHERE filepath=?

        """, (

            ocr_text,
            category,
            filepath

        ))

        self.connection.commit()

    def update_status(self, filepath, status):

        self.cursor.execute("""
        UPDATE screenshots

        SET status=?

        WHERE filepath=?

        """, (

            status,
            filepath

        ))

        self.connection.commit()

    def get_all_screenshots(self):

        self.cursor.execute("""
        SELECT
            filename,
            category,
            status
        FROM screenshots

        ORDER BY created_at DESC
        """)

        return self.cursor.fetchall()

    def get_pending_screenshots(self):

        self.cursor.execute("""
        SELECT *

        FROM screenshots

        WHERE status='PENDING'
        """)

        return self.cursor.fetchall()

    def close(self):

        self.connection.close()