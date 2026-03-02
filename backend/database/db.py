"""
Database initialization and connection management.
Supports PostgreSQL (production/AWS RDS) with SQLite fallback for demo.
"""
import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    """Initialize the database with the Flask app.

    Attempts PostgreSQL connection first. Falls back to SQLite if
    PostgreSQL is unavailable (for hackathon demo convenience).
    """
    # Check if PostgreSQL URI is configured but might be unavailable
    uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    
    if uri.startswith('postgresql'):
        # Try PostgreSQL first
        try:
            import psycopg2
            parts = _parse_pg_uri(uri)
            conn = psycopg2.connect(
                host=parts['host'], port=parts['port'],
                dbname=parts['dbname'], user=parts['user'],
                password=parts['password'], connect_timeout=3
            )
            conn.close()
            print("  [OK] PostgreSQL connection verified: " + parts['host'] + ":" + parts['port'])
        except Exception:
            # PostgreSQL not available - fallback to SQLite
            base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
            sqlite_path = os.path.join(base_dir, 'vaanipariksha.db')
            sqlite_uri = f'sqlite:///{sqlite_path}'
            app.config['SQLALCHEMY_DATABASE_URI'] = sqlite_uri
            print("  [WARN] PostgreSQL unavailable, using SQLite fallback")
            print("  [INFO] To use PostgreSQL: start local server or set AWS_RDS_HOST")
            print("  [OK] SQLite database: " + sqlite_path)

    db.init_app(app)

    with app.app_context():
        # Import models so they are registered with SQLAlchemy
        from backend.models import exam, question, session, response  # noqa: F401
        db.create_all()

    return db


def _parse_pg_uri(uri):
    """Parse a PostgreSQL URI into components."""
    # postgresql://user:pass@host:port/dbname
    from urllib.parse import urlparse
    parsed = urlparse(uri)
    return {
        'host': parsed.hostname or 'localhost',
        'port': str(parsed.port or 5432),
        'dbname': (parsed.path or '/vaanipariksha_db').lstrip('/'),
        'user': parsed.username or 'postgres',
        'password': parsed.password or '',
    }
