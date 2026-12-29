"""Entry point for the live server:  gunicorn wsgi:app

A free host erases local files when it restarts, so the sample database is
created again whenever it is missing.
"""
import os

from seed_data import DB_PATH, seed

if not os.path.exists(DB_PATH):
    seed()

from app import create_app  # noqa: E402

app = create_app()
