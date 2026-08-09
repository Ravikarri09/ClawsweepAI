# database/database.py

import sqlite3
from datetime import datetime, timedelta

from config import (
    DATABASE_PATH,
    REVIEW_AFTER_DAYS,
    DEFAULT_CATEGORY,
    REMIND_AFTER_DAYS
)


class Database:

    def __init__(self):

        self.connection = sqlite3.connect(DATABASE_PATH)
        self.connection.row_factory = sqlite3.Row
        self.cursor = self.connection.cursor()

        self.create_table()

    # --------------------------------------------------
    # TABLE
    # --------------------------------------------------

    def create_table(self):

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS screenshots(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            filename TEXT NOT NULL,

            filepath TEXT UNIQUE NOT NULL,

            created_at TEXT NOT NULL,

            ocr_text TEXT,

            category TEXT,

            status TEXT DEFAULT 'NEW',

            review_after TEXT,

            last_prompted TEXT,

            created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
        """)

        self.connection.commit()

    # --------------------------------------------------
    # INSERT
    # --------------------------------------------------

    def insert_screenshot(
        self,
        filename,
        filepath,
        created_at,
        ocr_text="",
        category=DEFAULT_CATEGORY
    ):

        try:

            # Convert created_at into datetime
            if isinstance(created_at, datetime):

                created_date = created_at

            else:

                try:
                    created_date = datetime.fromisoformat(created_at)

                except ValueError:
                    created_date = datetime.strptime(
                        created_at,
                        "%Y-%m-%d %H:%M:%S"
                    )

            # Calculate review date
            review_after_date = (
                created_date +
                timedelta(days=REVIEW_AFTER_DAYS)
            )

            review_after = review_after_date.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            # Decide initial status
            if review_after_date <= datetime.now():

                status = "PENDING"

            else:

                status = "NEW"

            self.cursor.execute("""
            INSERT INTO screenshots(

                filename,
                filepath,
                created_at,
                ocr_text,
                category,
                status,
                review_after

            )

            VALUES(?,?,?,?,?,?,?)

            """, (

                filename,
                filepath,
                created_date.strftime("%Y-%m-%d %H:%M:%S"),
                ocr_text,
                category,
                status,
                review_after

            ))

            self.connection.commit()

        except sqlite3.IntegrityError:

            print(f"{filename} already exists.")

        except Exception as e:

            print(f"Database Error : {e}")

    # --------------------------------------------------
    # READ
    # --------------------------------------------------

    def get_screenshot(self, filepath):

        self.cursor.execute("""

        SELECT *

        FROM screenshots

        WHERE filepath=?

        """, (filepath,))

        return self.cursor.fetchone()

    def get_all_screenshots(self):

        self.cursor.execute("""

        SELECT *

        FROM screenshots

        ORDER BY created_on DESC

        """)

        return self.cursor.fetchall()

    def get_pending_reviews(self):

        self.cursor.execute("""

        SELECT *

        FROM screenshots

        WHERE status='PENDING'

        ORDER BY review_after ASC

        """)

        return self.cursor.fetchall()

    # --------------------------------------------------
    # UPDATE
    # --------------------------------------------------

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

        """,

        (

            ocr_text,

            category,

            filepath

        ))

        self.connection.commit()

    def update_status(

        self,

        filepath,

        status

    ):

        self.cursor.execute("""

        UPDATE screenshots

        SET

            status=?,
            last_prompted=?

        WHERE filepath=?

        """,

        (

            status,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            filepath

        ))

        self.connection.commit()

    # --------------------------------------------------
    # REVIEW SYSTEM
    # --------------------------------------------------

    def activate_pending_reviews(self):

        self.cursor.execute("""

        UPDATE screenshots

        SET status='PENDING'

        WHERE

            status='NEW'

        AND

            datetime(review_after)

            <= datetime('now')

        """)

        self.connection.commit()

    def remind_later(self, filepath):

        next_review = (

            datetime.now()

            + timedelta(days=REMIND_AFTER_DAYS)

        ).strftime("%Y-%m-%d %H:%M:%S")

        self.cursor.execute("""

        UPDATE screenshots

        SET

            status='NEW',

            review_after=?,

            last_prompted=?

        WHERE filepath=?

        """,

        (

            next_review,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            filepath

        ))

        self.connection.commit()

    # --------------------------------------------------
    # DELETE
    # --------------------------------------------------

    def delete_record(self, filepath):

        self.cursor.execute("""

        DELETE

        FROM screenshots

        WHERE filepath=?

        """, (filepath,))

        self.connection.commit()

    # --------------------------------------------------
    # CLOSE
    # --------------------------------------------------

    def close(self):

        self.connection.close()