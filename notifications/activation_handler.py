"""Strict URI parsing and a durable inbox: activation never directly deletes files."""
import re
from urllib.parse import urlsplit, parse_qs, urlencode
from core.time_utils import stamp

SCHEME = 'clawsweep-ai'
ACTIONS = {'approve', 'keep', 'cancel', 'open', 'smoke'}


def action_uri(request_id, action, token):
    return f'{SCHEME}://action?{urlencode(dict(request=request_id, action=action, token=token))}'


def parse_activation(uri):
    if not isinstance(uri, str) or len(uri) > 512:
        raise ValueError('Invalid activation')
    parts = urlsplit(uri)
    if parts.scheme != SCHEME or parts.netloc != 'action' or parts.path not in ('', '/') or parts.fragment:
        raise ValueError('Invalid activation endpoint')
    values = parse_qs(parts.query, strict_parsing=True, max_num_fields=3)
    if set(values) != {'request', 'action', 'token'} or any(len(v) != 1 for v in values.values()):
        raise ValueError('Invalid activation fields')
    request, action, token = (values[key][0] for key in ('request', 'action', 'token'))
    if not re.fullmatch(r'[0-9a-f]{32}', request) or action not in ACTIONS or not re.fullmatch(r'[A-Za-z0-9_-]{32,64}', token):
        raise ValueError('Invalid activation values')
    return request, action, token


def enqueue(database, uri):
    import hmac
    request, action, token = parse_activation(uri)
    with database.transaction() as connection:
        row = connection.execute('SELECT token,status FROM cleanup_requests WHERE id=?', (request,)).fetchone()
        if not row or not hmac.compare_digest(row['token'], token):
            return False
        allowed = {'PENDING_APPROVAL': {'approve', 'keep', 'open'}, 'APPROVED': {'cancel', 'open'},
                   'FAILED': {'keep', 'cancel', 'open'}, 'SMOKE': {'smoke'}}
        if action not in allowed.get(row['status'], set()):
            return False
        if action == 'open':
            # Opening Explorer is repeatable; consent decisions remain single-use.
            reopened = connection.execute("UPDATE action_inbox SET handled_at=NULL,result=NULL,created_at=? WHERE request_id=? AND action='open' AND token=? AND handled_at IS NOT NULL",
                                          (stamp(), request, token))
            if reopened.rowcount:
                return True
        cursor = connection.execute('INSERT OR IGNORE INTO action_inbox(request_id,action,token,created_at) VALUES(?,?,?,?)',
                                    (request, action, token, stamp()))
        return cursor.rowcount == 1
