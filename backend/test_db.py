import sys
import re
from pathlib import Path
from sqlalchemy import inspect, text

from app.core.config import settings
from app.db.session import engine
from app.db.init_db import init_db

def run_test():
    db_url = settings.DATABASE_URL.strip() if settings.DATABASE_URL else ''
    is_url_loaded = bool(db_url)

    connection_status = 'FAILED'
    tables_initialized = 'NO'
    created_tables = []
    error_msg = None

    if is_url_loaded and engine is not None:
        try:
            with engine.connect() as conn:
                conn.execute(text('SELECT 1'))
            connection_status = 'SUCCESS'

            init_db()

            inspector = inspect(engine)
            tables = inspector.get_table_names()
            has_ideas = "business_ideas" in tables
            has_analyses = "business_analyses" in tables
            if has_ideas and has_analyses:
                tables_initialized = "YES"
        except Exception as e:
            raw_err = str(e)
            scrubbed_err = re.sub(r':[^@]+@', ':****@', raw_err)
            error_msg = scrubbed_err

    has_ideas = "YES" if 'has_ideas' in locals() and has_ideas else "NO"
    has_analyses = "YES" if 'has_analyses' in locals() and has_analyses else "NO"

    print("\nDATABASE_URL loaded:", "YES" if is_url_loaded else "NO")
    print("PostgreSQL connection:", connection_status)
    print("Tables initialized:", tables_initialized)
    print("business_ideas table exists:", has_ideas)
    print("business_analyses table exists:", has_analyses)
    if error_msg:
        print("Error Details:", error_msg)
    print()

if __name__ == '__main__':
    run_test()
