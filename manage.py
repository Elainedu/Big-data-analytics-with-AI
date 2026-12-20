#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def _normalize_backend_name(raw_backend):
    """Normalize backend alias into sqlite/mongodb."""
    backend = str(raw_backend or "").strip().lower()
    if backend in {"mongodb", "mongo", "nosql"}:
        return "mongodb"
    return "sqlite"


def _maybe_bootstrap_mongodb(argv):
    """
    Auto-check/start MongoDB before `runserver` starts.

    This keeps startup behavior consistent when backend is mongodb.
    """
    if os.environ.get("MONGO_BOOTSTRAP_DONE") == "1":
        # Prevent duplicate bootstrap in the same process.
        return

    if len(argv) < 2:
        return

    command = str(argv[1]).strip().lower()
    if command != "runserver":
        return

    backend = _normalize_backend_name(
        os.environ.get("STREAM_DATA_BACKEND", "mongodb")
    )
    if backend != "mongodb":
        # Skip bootstrap for sqlite mode.
        return

    try:
        from mongo_bootstrap import ensure_mongodb_running_from_env
    except Exception as exc:
        print("Cannot load mongo bootstrap helper: {}".format(exc), file=sys.stderr)
        raise SystemExit(1)

    ok, message = ensure_mongodb_running_from_env()
    print(message)
    if not ok:
        # If MongoDB is unavailable on this machine, degrade to sqlite so
        # `python manage.py runserver` can still start the website.
        os.environ["STREAM_DATA_BACKEND"] = "sqlite"
        print("Fallback: STREAM_DATA_BACKEND=sqlite for this run.")
        return

    os.environ["MONGO_BOOTSTRAP_DONE"] = "1"


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'website_configs.settings')
    # Ensure MongoDB is ready when using mongodb backend + runserver.
    _maybe_bootstrap_mongodb(sys.argv)
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
