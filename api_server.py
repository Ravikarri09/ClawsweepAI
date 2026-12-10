"""Optional loopback integration: enqueue processing; never exposes OCR or deletion."""
from fastapi import FastAPI
from core.config import Config
from core.app import database_for
from core.time_utils import stamp

app = FastAPI(title='ClawSweep optional integration', docs_url=None, redoc_url=None)


@app.get('/health')
def health():
    return {'service': 'ClawSweep optional integration', 'background_service_required': True}


@app.post('/process')
def process():
    database = database_for(Config())
    database.execute("INSERT INTO action_inbox(action,created_at) VALUES('process',?)", (stamp(),))
    return {'queued': True}
