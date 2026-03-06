"""
GridFS Utilities — Store and retrieve files from MongoDB.
"""
from gridfs import GridFS
from bson.objectid import ObjectId
from backend.database.db import get_db

def get_fs():
    """Get the GridFS instance."""
    db = get_db()
    return GridFS(db)

def save_file_to_gridfs(file_data, filename, content_type='application/pdf'):
    """Save a file (bytes or file-like object) to GridFS and return its ObjectId string."""
    fs = get_fs()
    file_id = fs.put(file_data, filename=filename, content_type=content_type)
    return str(file_id)

def get_file_from_gridfs(file_id_str):
    """Retrieve a file from GridFS by its ObjectId string. Returns a GridOut object."""
    fs = get_fs()
    try:
        return fs.get(ObjectId(file_id_str))
    except Exception as e:
        print(f"Error retrieving file {file_id_str} from GridFS: {e}")
        return None

def delete_file_from_gridfs(file_id_str):
    """Delete a file from GridFS."""
    fs = get_fs()
    try:
        fs.delete(ObjectId(file_id_str))
        return True
    except Exception as e:
        print(f"Error deleting file {file_id_str} from GridFS: {e}")
        return False
