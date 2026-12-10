"""Permitted transitions; deletion also has independent consent and integrity guards."""
TRANSITIONS = {
    'NEW': {'PROCESSING', 'MISSING', 'FAILED'},
    'PROCESSING': {'ORGANIZED', 'PROTECTED', 'FAILED', 'MISSING'},
    'ORGANIZED': {'GARBAGE', 'PROTECTED', 'MISSING', 'PROCESSING'},
    'GARBAGE': {'PENDING_APPROVAL', 'FAILED', 'MISSING'},
    'PENDING_APPROVAL': {'APPROVED', 'RESTORED', 'CANCELLED', 'FAILED', 'MISSING'},
    'APPROVED': {'RECYCLED', 'DELETED', 'CANCELLED', 'RESTORED', 'FAILED', 'MISSING'},
    'RESTORED': {'PROTECTED'}, 'CANCELLED': {'PROTECTED'},
    'PROTECTED': {'MISSING', 'PROCESSING'},
    'FAILED': {'PROCESSING', 'MISSING', 'RESTORED', 'CANCELLED'},
    'MISSING': {'PROCESSING', 'PROTECTED'}, 'RECYCLED': set(), 'DELETED': set(),
}


def transition(connection, screenshot_id, target):
    row = connection.execute('SELECT status FROM screenshots WHERE id=?', (screenshot_id,)).fetchone()
    if not row or target not in TRANSITIONS.get(row['status'], set()):
        raise ValueError('Invalid screenshot state transition')
    connection.execute('UPDATE screenshots SET status=? WHERE id=?', (target, screenshot_id))
