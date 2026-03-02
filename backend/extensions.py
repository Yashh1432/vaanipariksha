"""
Flask Extensions Initialization
This file creates unattached extension instances, helping avoid circular imports.
"""
from flask_caching import Cache

# Define Cache instance (SimpleCache corresponds to local memory)
cache = Cache(config={'CACHE_TYPE': 'SimpleCache', 'CACHE_DEFAULT_TIMEOUT': 300})
