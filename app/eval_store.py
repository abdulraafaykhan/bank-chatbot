"""Read-only access to the evaluation database from the running app.

The evaluation runner writes its results (and the traces of its runs) to the database named in config/eval.yaml (it must end with _eval).
The app reads them from there to show the Evaluation page. This class has no write method, so no route can change what a run stored.
"""
from app.db import get_client


def eval_db_name() -> str:
    from eval.config import load_eval_config
    name = load_eval_config().db_name
    # The same rule the runner enforces: a name without the suffix could be the demo database.
    if not name.endswith('_eval'):
        raise RuntimeError('eval.db_name must end with _eval')
    return name


class EvalStore:
    def __init__(self, db=None):
        self._db = db

    @property
    def db(self):
        if self._db is None:
            self._db = get_client()[eval_db_name()]
        return self._db

    def one(self, name: str, query: dict, **kwargs):
        return self.db[name].find_one(query, **kwargs)

    def find(self, name: str, query: dict, *, sort=None, limit: int = 0, projection=None):
        cursor = self.db[name].find(query, projection)
        if sort:
            cursor = cursor.sort(sort)
        if limit:
            cursor = cursor.limit(limit)
        return list(cursor)


def get_eval_store() -> EvalStore:
    return EvalStore()
