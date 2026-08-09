from database.database import Database


class GUIController:

    def __init__(self):

        self.db = Database()

    def get_first_pending(self):

        screenshots = self.db.get_pending_reviews()

        if screenshots:
            return screenshots[0]

        return None

    def close(self):

        self.db.close()