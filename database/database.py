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

        self.connection = sqlite3.connect(
            DATABASE_PATH,
            check_same_thread=False
        )

        self.connection.row_factory = sqlite3.Row

        self.cursor = self.connection.cursor()

        self.create_table()

    # ==================================================
    # TABLE / DATABASE SETUP
    # ==================================================

    def create_table(self):

        # ------------------------------------------------
        # Create table for NEW databases
        # ------------------------------------------------

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS screenshots(

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                filename TEXT NOT NULL,

                filepath TEXT UNIQUE NOT NULL,

                created_at TEXT NOT NULL,

                ocr_text TEXT,

                category TEXT DEFAULT 'Uncategorized',

                status TEXT DEFAULT 'NEW',

                review_after TEXT,

                last_prompted TEXT,

                perceptual_hash TEXT,

                created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        # ------------------------------------------------
        # Migration for OLD databases
        # ------------------------------------------------

        self.cursor.execute("""
            PRAGMA table_info(screenshots)
        """)

        columns = [
            row["name"]
            for row in self.cursor.fetchall()
        ]

        # Add perceptual_hash if old database doesn't
        # have the column yet.

        if "perceptual_hash" not in columns:

            print(
                "🔧 Database migration: "
                "adding perceptual_hash column..."
            )

            self.cursor.execute("""
                ALTER TABLE screenshots
                ADD COLUMN perceptual_hash TEXT
            """)

        # ------------------------------------------------
        # Make perceptual hashes searchable
        #
        # IMPORTANT:
        # Do NOT make this UNIQUE.
        #
        # Multiple visually identical screenshots can
        # legitimately have the same perceptual hash.
        # ------------------------------------------------

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_screenshots_perceptual_hash
            ON screenshots(perceptual_hash)
        """)
        self.cursor.execute("""
    CREATE TABLE IF NOT EXISTS notification_log(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        notification_type TEXT NOT NULL,
        notification_date TEXT NOT NULL,
        pending_count INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(notification_type, notification_date)
    )
""")

        self.connection.commit()

    # ==================================================
    # INSERT
    # ==================================================

    def insert_screenshot(
        self,
        filename,
        filepath,
        created_at,
        ocr_text="",
        category=DEFAULT_CATEGORY,
        perceptual_hash=None
    ):

        try:

            # ------------------------------------------------
            # Convert created_at to datetime
            # ------------------------------------------------

            if isinstance(created_at, datetime):

                created_date = created_at

            else:

                try:

                    created_date = datetime.fromisoformat(
                        created_at
                    )

                except (ValueError, TypeError):

                    created_date = datetime.strptime(
                        created_at,
                        "%Y-%m-%d %H:%M:%S"
                    )

            # ------------------------------------------------
            # Calculate review date
            # ------------------------------------------------

            review_after_date = (
                created_date
                + timedelta(days=REVIEW_AFTER_DAYS)
            )

            review_after = review_after_date.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            # ------------------------------------------------
            # Initial status
            # ------------------------------------------------

            if review_after_date <= datetime.now():

                status = "PENDING"

            else:

                status = "NEW"

            # ------------------------------------------------
            # Insert
            # ------------------------------------------------

            self.cursor.execute("""
                INSERT INTO screenshots(

                    filename,
                    filepath,
                    created_at,
                    ocr_text,
                    category,
                    status,
                    review_after,
                    perceptual_hash

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            """, (

                filename,

                filepath,

                created_date.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),

                ocr_text,

                category,

                status,

                review_after,

                perceptual_hash

            ))

            self.connection.commit()

            return True

        except sqlite3.IntegrityError as e:

            self.connection.rollback()

            print(
                f"⚠️ Database Integrity Error: {e}"
            )

            return False

        except Exception as e:

            self.connection.rollback()

            print(
                f"❌ Database Error: {e}"
            )

            return False

    # ==================================================
    # GET SCREENSHOT BY FILEPATH
    # ==================================================

    def get_screenshot(self, filepath):

        self.cursor.execute("""
            SELECT *
            FROM screenshots
            WHERE filepath = ?
        """, (filepath,))

        return self.cursor.fetchone()

    # ==================================================
    # GET ALL SCREENSHOTS
    # ==================================================

    def get_all_screenshots(self):

        self.cursor.execute("""
            SELECT *
            FROM screenshots
            ORDER BY created_at DESC
        """)

        return self.cursor.fetchall()

    # ==================================================
    # GET SCREENSHOTS THAT HAVE HASHES
    # ==================================================

    def get_all_screenshot_hashes(self):

        self.cursor.execute("""
            SELECT
                id,
                filename,
                filepath,
                category,
                status,
                perceptual_hash
            FROM screenshots
            WHERE perceptual_hash IS NOT NULL
              AND perceptual_hash != ''
        """)

        return self.cursor.fetchall()

    # ==================================================
    # GET SCREENSHOT BY PERCEPTUAL HASH
    # ==================================================

    def get_screenshot_by_hash(self, perceptual_hash):

        self.cursor.execute("""
            SELECT *
            FROM screenshots
            WHERE perceptual_hash = ?
            LIMIT 1
        """, (perceptual_hash,))

        return self.cursor.fetchone()

    # ==================================================
    # GET PENDING REVIEWS
    # ==================================================

    def get_pending_reviews(self):

        self.cursor.execute("""
            SELECT *
            FROM screenshots
            WHERE status = 'PENDING'
            ORDER BY review_after ASC
        """)

        return self.cursor.fetchall()

    # ==================================================
    # UPDATE OCR + CATEGORY
    # ==================================================

    def update_ocr_and_category(
        self,
        filepath,
        ocr_text,
        category
    ):

        self.cursor.execute("""
            UPDATE screenshots

            SET
                ocr_text = ?,
                category = ?

            WHERE filepath = ?
        """, (

            ocr_text,
            category,
            filepath

        ))

        self.connection.commit()

    # ==================================================
    # UPDATE PERCEPTUAL HASH
    # ==================================================

    def update_perceptual_hash(
        self,
        filepath,
        perceptual_hash
    ):

        self.cursor.execute("""
            UPDATE screenshots

            SET perceptual_hash = ?

            WHERE filepath = ?
        """, (

            perceptual_hash,
            filepath

        ))

        self.connection.commit()

    # ==================================================
    # UPDATE STATUS
    # ==================================================

    def update_status(
        self,
        filepath,
        status
    ):

        self.cursor.execute("""
            UPDATE screenshots

            SET
                status = ?,
                last_prompted = ?

            WHERE filepath = ?
        """, (

            status,

            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),

            filepath

        ))

        self.connection.commit()

    # ==================================================
    # ACTIVATE PENDING REVIEWS
    # ==================================================

    def activate_pending_reviews(self):

        self.cursor.execute("""
            UPDATE screenshots

            SET status = 'PENDING'

            WHERE
                status = 'NEW'

            AND
                datetime(review_after)
                <= datetime('now')
        """)

        self.connection.commit()

    # ==================================================
    # REMIND LATER
    # ==================================================

    def remind_later(self, filepath):

        next_review = (
            datetime.now()
            + timedelta(days=REMIND_AFTER_DAYS)
        ).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        now = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        self.cursor.execute("""
            UPDATE screenshots

            SET
                status = 'NEW',
                review_after = ?,
                last_prompted = ?

            WHERE filepath = ?
        """, (

            next_review,
            now,
            filepath

        ))

        self.connection.commit()

    # ==================================================
    # DELETE DATABASE RECORD
    # ==================================================

    def delete_record(self, filepath):

        try:

            self.cursor.execute("""
                DELETE FROM screenshots
                WHERE filepath = ?
            """, (filepath,))

            self.connection.commit()

            return True

        except Exception as e:

            self.connection.rollback()

            print(
                f"❌ Database delete error: {e}"
            )

            return False

    # ==================================================
    # STATISTICS
    # ==================================================

    def get_statistics(self):

        stats = {}

        # ------------------------------------------------
        # Total
        # ------------------------------------------------

        self.cursor.execute("""
            SELECT COUNT(*)
            FROM screenshots
        """)

        stats["total"] = self.cursor.fetchone()[0]

        # ------------------------------------------------
        # Pending
        # ------------------------------------------------

        self.cursor.execute("""
            SELECT COUNT(*)
            FROM screenshots
            WHERE status = 'PENDING'
        """)

        stats["pending"] = self.cursor.fetchone()[0]

        # ------------------------------------------------
        # Kept
        # ------------------------------------------------

        self.cursor.execute("""
            SELECT COUNT(*)
            FROM screenshots
            WHERE status = 'KEEP'
        """)

        stats["kept"] = self.cursor.fetchone()[0]

        # ------------------------------------------------
        # Deleted
        # ------------------------------------------------

        self.cursor.execute("""
            SELECT COUNT(*)
            FROM screenshots
            WHERE status = 'DELETE'
        """)

        stats["deleted"] = self.cursor.fetchone()[0]

        # ------------------------------------------------
        # New
        # ------------------------------------------------

        self.cursor.execute("""
            SELECT COUNT(*)
            FROM screenshots
            WHERE status = 'NEW'
        """)

        stats["new"] = self.cursor.fetchone()[0]

        # ------------------------------------------------
        # Reminded
        # ------------------------------------------------

        stats["reminded"] = stats["new"]

        return stats

    # ==================================================
    # CLOSE
    # ==================================================
    def update_perceptual_hash(self, filepath, perceptual_hash):

        self.cursor.execute("""
        UPDATE screenshots
        SET perceptual_hash=?
        WHERE filepath=?
    """, (
        perceptual_hash,
        filepath
    ))

        self.connection.commit()
    def was_notified_today(self, notification_type="REVIEW"):
        today = datetime.now().strftime("%Y-%m-%d")

        self.cursor.execute("""
        SELECT 1
        FROM notification_log
        WHERE notification_type = ?
        AND notification_date = ?
        LIMIT 1
    """, (notification_type, today))

        return self.cursor.fetchone() is not None


    def record_notification(
        self,
        pending_count,
        notification_type="REVIEW"):
        today = datetime.now().strftime("%Y-%m-%d")
        try:

            self.cursor.execute("""
            INSERT INTO notification_log(
                notification_type,
                notification_date,
                pending_count
            )
            VALUES (?, ?, ?)
        """, (notification_type,today,pending_count))

            self.connection.commit()

            return True

        except sqlite3.IntegrityError:
        
            self.connection.rollback()
            return False
    def get_latest_screenshot(self):

        self.cursor.execute("""
        SELECT *
        FROM screenshots
        ORDER BY created_on DESC, id DESC
        LIMIT 1
    """)

        return self.cursor.fetchone()
    def close(self):

        if self.connection:

            self.connection.close()