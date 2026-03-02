"""VaaniPariksha Configuration Module"""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'vaanipariksha-dev-secret-key-change-in-prod')

    # Database: AWS RDS if configured, else local PostgreSQL
    @staticmethod
    def _get_db_uri():
        if os.environ.get('DATABASE_URL'):
            return os.environ['DATABASE_URL']
        rds_host = os.environ.get('AWS_RDS_HOST')
        if rds_host:
            rds_user = os.environ.get('AWS_RDS_USER', 'postgres')
            rds_pass = os.environ.get('AWS_RDS_PASSWORD', '')
            rds_port = os.environ.get('AWS_RDS_PORT', '5432')
            rds_db = os.environ.get('AWS_RDS_DB', 'vaanipariksha_db')
            return f'postgresql://{rds_user}:{rds_pass}@{rds_host}:{rds_port}/{rds_db}'
        return 'postgresql://postgres:postgres@localhost:5432/vaanipariksha_db'

    SQLALCHEMY_DATABASE_URI = _get_db_uri.__func__()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Upload settings
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 52428800))  # 50MB
    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.environ.get('UPLOAD_FOLDER', 'uploads'))
    GENERATED_PDFS_FOLDER = os.path.join(BASE_DIR, 'generated_pdfs')
    TEMP_AUDIO_FOLDER = os.path.join(BASE_DIR, 'temp_audio')

    # Allowed extensions
    ALLOWED_EXTENSIONS = {'pdf'}

    # Security
    ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', 'vaanipariksha-default-enc-key!!')

    # Vosk
    VOSK_MODEL_PATH = os.environ.get('VOSK_MODEL_PATH', os.path.join(BASE_DIR, 'models_vosk', 'vosk-model-small-en-us-0.15'))

    # Session settings
    AUTO_SAVE_INTERVAL = 30  # seconds
    EXAM_TIME_ALERTS = [0.75, 0.90, 0.95]  # percentage thresholds

    # Voice settings
    DEFAULT_TTS_RATE = 150  # words per minute
    MIN_TTS_RATE = 75
    MAX_TTS_RATE = 300
    CONFIDENCE_THRESHOLD = 0.7

    # Logging
    LOG_DIR = os.path.join(BASE_DIR, 'logs')
    LOG_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
    LOG_BACKUP_COUNT = 3
    LOG_LEVEL = 'INFO'



class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False


class AWSConfig(ProductionConfig):
    """AWS EC2 + RDS + S3 deployment configuration.
    NO Lambda. NO Bedrock. NO SageMaker. NO DynamoDB.
    """
    DEBUG = False
    AWS_DEPLOYMENT = True
    AWS_S3_BUCKET = os.environ.get('AWS_S3_BUCKET', 'vaanipariksha-pdfs')
    AWS_S3_REGION = os.environ.get('AWS_S3_REGION', 'ap-south-1')


config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'aws': AWSConfig,
    'default': DevelopmentConfig
}
