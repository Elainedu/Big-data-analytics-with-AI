"""
Data access layer for app_stream.

Why CSV is still kept:
- CSV is the seed source for first-time initialization.
- If DB is empty, CSV is used to bootstrap DB content.
- This keeps deployment simple and avoids a blank page on first run.
"""

import ast
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.db import transaction
from django.db.utils import OperationalError, ProgrammingError

from .models import StreamPayload


# Source dataset used for initial load/sync.
DATASET_PATH = Path(__file__).resolve().parent / "dataset" / "pk_taipei_mayor_election.csv"

# Required keys expected by frontend app_stream page.
REQUIRED_KEYS = {
    "list_freq_daily_line_chart",
    "list_pkNames",
    "list_colors",
    "list_photos",
    "list_freq_news_category",
    "list_category",
    "list_sentiInfo",
    "list_total_articles",
    "list_total_frequency",
}


def _normalize_backend_name(raw_backend):
    """
    Normalize backend alias into canonical name.

    Accepted mongodb aliases: mongo, mongodb, nosql.
    """
    backend = str(raw_backend or "").strip().lower()
    if backend in {"mongo", "mongodb", "nosql"}:
        return "mongodb"
    return "sqlite"


def get_stream_backend():
    """Read active backend from Django settings."""
    return _normalize_backend_name(getattr(settings, "STREAM_DATA_BACKEND", "mongodb"))


def _parse_value(raw_value):
    """Parse stringified Python literal from CSV into Python objects."""
    if not isinstance(raw_value, str):
        return raw_value
    try:
        return ast.literal_eval(raw_value)
    except (ValueError, SyntaxError):
        return raw_value


def _is_complete_payload(payload):
    """Check if payload contains all keys required by frontend."""
    return REQUIRED_KEYS.issubset(set(payload.keys()))


def load_csv_payload():
    """
    Read seed CSV and convert to dict payload.

    Output shape:
    {
        "list_pkNames": [...],
        "list_colors": [...],
        ...
    }
    """
    df_data = pd.read_csv(DATASET_PATH)
    payload = {}
    for key, value in zip(df_data["name"], df_data["value"]):
        payload[str(key)] = _parse_value(value)
    return payload


def load_db_payload():
    """Load payload from SQLite table app_stream_streampayload."""
    payload = {}
    try:
        rows = StreamPayload.objects.all()
    except (OperationalError, ProgrammingError):
        # Migration/table may not exist yet.
        return payload

    for row in rows:
        try:
            payload[row.key] = json.loads(row.value_text)
        except (TypeError, ValueError):
            payload[row.key] = row.value_text
    return payload


def sync_csv_to_db(replace=False):
    """
    Sync CSV seed data into SQLite.

    replace=True will delete old rows first.
    """
    payload = load_csv_payload()
    with transaction.atomic():
        if replace:
            StreamPayload.objects.all().delete()
        for key, value in payload.items():
            StreamPayload.objects.update_or_create(
                key=key,
                defaults={
                    "value_text": json.dumps(value, ensure_ascii=False),
                    "source_file": DATASET_PATH.name,
                },
            )
    return len(payload)


_mongo_client = None  # module-level singleton connection pool


def _get_mongo_collection():
    """Return (client, collection) using a module-level connection pool.

    MongoClient is thread-safe and maintains its own internal connection pool,
    so creating it once per process is both correct and efficient.
    """
    global _mongo_client

    try:
        from pymongo import MongoClient
    except Exception as exc:
        raise RuntimeError(
            "pymongo is required for MongoDB backend. Install with: pip install pymongo"
        ) from exc

    uri = getattr(settings, "MONGODB_URI", "mongodb://127.0.0.1:27017")
    db_name = getattr(settings, "MONGODB_DB", "website_news_analysis")
    coll_name = getattr(settings, "MONGODB_COLLECTION", "stream_payload")

    if _mongo_client is None:
        try:
            _mongo_client = MongoClient(uri, serverSelectionTimeoutMS=2000)
            _mongo_client.admin.command("ping")
        except Exception as exc:
            _mongo_client = None
            raise RuntimeError("Cannot connect to MongoDB at {}. {}".format(uri, exc)) from exc

    return _mongo_client, _mongo_client[db_name][coll_name]


def load_mongo_payload():
    """Load payload document values from MongoDB collection."""
    payload = {}
    _client, collection = _get_mongo_collection()
    for doc in collection.find({}, {"_id": 0, "key": 1, "value": 1}):
        key = doc.get("key")
        if key:
            payload[str(key)] = doc.get("value")
    return payload


def sync_csv_to_mongo(replace=False):
    """
    Sync CSV seed data into MongoDB.

    Each key is stored as one document:
    {key, value, source_file, updated_at}
    """
    payload = load_csv_payload()
    _client, collection = _get_mongo_collection()
    if replace:
        collection.delete_many({})
    now = datetime.now(timezone.utc)
    for key, value in payload.items():
        collection.update_one(
            {"key": key},
            {
                "$set": {
                    "key": key,
                    "value": value,
                    "source_file": DATASET_PATH.name,
                    "updated_at": now,
                }
            },
            upsert=True,
        )
    return len(payload)


def get_stream_payload(backend=None):
    """
    Return payload for frontend from selected DB backend.

    Behavior:
    - Try DB first (mongodb/sqlite).
    - If DB payload incomplete, sync CSV -> DB, then read DB again.
    - If still incomplete, raise runtime error.
    """
    selected_backend = _normalize_backend_name(backend or get_stream_backend())

    if selected_backend == "mongodb":
        mongo_payload = load_mongo_payload()
        if _is_complete_payload(mongo_payload):
            return mongo_payload
        sync_csv_to_mongo(replace=True)
        mongo_payload = load_mongo_payload()
        if _is_complete_payload(mongo_payload):
            return mongo_payload
        raise RuntimeError("MongoDB payload is incomplete after sync.")

    db_payload = load_db_payload()
    if _is_complete_payload(db_payload):
        return db_payload
    try:
        sync_csv_to_db(replace=True)
    except (OperationalError, ProgrammingError) as exc:
        raise RuntimeError(
            "SQLite table is not ready. Run: python manage.py migrate"
        ) from exc

    db_payload = load_db_payload()
    if _is_complete_payload(db_payload):
        return db_payload
    raise RuntimeError("SQLite payload is incomplete after sync.")


def sync_csv_to_backend(backend=None, replace=False):
    """
    Sync CSV into currently selected backend.

    Return tuple: (inserted_rows, backend_name)
    """
    selected_backend = _normalize_backend_name(backend or get_stream_backend())
    if selected_backend == "mongodb":
        return sync_csv_to_mongo(replace=replace), selected_backend
    return sync_csv_to_db(replace=replace), selected_backend
