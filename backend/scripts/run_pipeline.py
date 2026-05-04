"""Run the full pipeline once from the command line.

Usage:
    python -m scripts.run_pipeline
"""
from __future__ import annotations

import logging

from app.config import get_settings
from app.db import init_db, session_scope
from app.services.pipeline import run_full_cycle

logging.basicConfig(level=get_settings().log_level, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    init_db()
    with session_scope() as db:
        result = run_full_cycle(db)
    print(result)


if __name__ == "__main__":
    main()
