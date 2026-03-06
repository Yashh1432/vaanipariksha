"""
Database initialization and connection management.
Supports MongoDB.
"""
import os
from pymongo import MongoClient
import pymongo

db = None
client = None

def init_db(app):
    """Initialize the MongoDB database with the Flask app."""
    global db, client
    
    uri = app.config.get('MONGO_URI')
    
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        # Verify connection
        client.admin.command('ping')
        
        # Get database name from URI, default to vaanipariksha_db
        db = client.get_database()
        
        # Create indexes if they don't exist
        with app.app_context():
            _create_indexes()
            
        print(f"  [OK] MongoDB connection verified: {uri.split('@')[-1] if '@' in uri else uri}")
    except Exception as e:
        print(f"  [ERROR] MongoDB unavailable: {e}")
        print("  [INFO] Please start MongoDB server or configure MONGO_URI")

def _create_indexes():
    """Create commonly queried indexes"""
    if db is None:
        return
        
    try:
        # Sessions indexes
        if 'sessions' in db.list_collection_names():
            db.sessions.create_index([("exam_id", pymongo.ASCENDING)])
            db.sessions.create_index([("student_enrollment", pymongo.ASCENDING)])

        # Questions index
        if 'questions' in db.list_collection_names():
            db.questions.create_index([("exam_id", pymongo.ASCENDING), ("question_order_index", pymongo.ASCENDING)])
    except Exception as e:
        print(f"  [WARN] Failed to create indexes: {e}")

def get_db():
    return db

