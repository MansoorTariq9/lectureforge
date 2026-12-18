from app.main import app
from app.services import storage

storage.init_db()

__all__ = ["app"]
