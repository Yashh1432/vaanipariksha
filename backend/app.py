"""
Flask application factory for VaaniPariksha.
"""
import os
from flask import Flask
from flask_cors import CORS
from config import config_by_name
from backend.database.db import init_db
from backend.extensions import cache
from backend.utils.logger import setup_logger


def create_app(config_name='default'):
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend', 'templates'),
        static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend', 'static')
    )

    # Load configuration
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))
    
    # Initialize Logger
    setup_logger(app)

    # Enable CORS
    CORS(app)
    
    # Initialize Cache
    cache.init_app(app)

    # Ensure required directories exist
    for folder in [app.config['UPLOAD_FOLDER'],
                   app.config['GENERATED_PDFS_FOLDER'],
                   app.config['TEMP_AUDIO_FOLDER']]:
        os.makedirs(folder, exist_ok=True)

    # Initialize database
    init_db(app)

    # Register blueprints
    from backend.routes.pages import pages_bp
    from backend.routes.upload import upload_bp
    from backend.routes.exam import exam_bp
    from backend.routes.voice import voice_bp
    from backend.routes.admin import admin_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(upload_bp, url_prefix='/api')
    app.register_blueprint(exam_bp, url_prefix='/api')
    app.register_blueprint(voice_bp, url_prefix='/api')
    app.register_blueprint(admin_bp, url_prefix='/api')

    return app
