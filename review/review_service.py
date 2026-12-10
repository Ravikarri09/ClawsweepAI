"""Compatibility adapter: review decisions always enter the authenticated inbox."""
from notifications.activation_handler import enqueue, action_uri


class ReviewService:
    def __init__(self, database):
        self.db = database

    def decide(self, request_id, action):
        request = self.db.one('SELECT * FROM cleanup_requests WHERE id=?', (request_id,))
        return bool(request and enqueue(self.db, action_uri(request_id, action, request['token'])))
