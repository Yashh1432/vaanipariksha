"""
AWS Configuration for VaaniPariksha (EC2 + S3 + RDS only).

Architecture:
  Blind Student -> Flask App (EC2) -> PostgreSQL (RDS) -> S3 (PDF Storage)

NO Lambda, NO Bedrock, NO SageMaker, NO DynamoDB.
"""
import os

# ---- AWS Configuration ----
AWS_DEPLOYMENT = os.environ.get('AWS_DEPLOYMENT', 'false').lower() == 'true'

# S3 Configuration (PDF storage -- uploads & generated PDFs)
AWS_S3_BUCKET = os.environ.get('AWS_S3_BUCKET', 'vaanipariksha-pdfs')
AWS_S3_REGION = os.environ.get('AWS_S3_REGION', 'ap-south-1')
AWS_S3_UPLOAD_PREFIX = 'uploads/'
AWS_S3_GENERATED_PREFIX = 'generated_pdfs/'

# RDS PostgreSQL Configuration
AWS_RDS_HOST = os.environ.get('AWS_RDS_HOST', '')
AWS_RDS_PORT = os.environ.get('AWS_RDS_PORT', '5432')
AWS_RDS_DB = os.environ.get('AWS_RDS_DB', 'vaanipariksha_db')
AWS_RDS_USER = os.environ.get('AWS_RDS_USER', 'postgres')
AWS_RDS_PASSWORD = os.environ.get('AWS_RDS_PASSWORD', '')


def get_rds_uri():
    """Build PostgreSQL URI for Amazon RDS."""
    if AWS_RDS_HOST:
        return (
            f'postgresql://{AWS_RDS_USER}:{AWS_RDS_PASSWORD}'
            f'@{AWS_RDS_HOST}:{AWS_RDS_PORT}/{AWS_RDS_DB}'
        )
    return None


def _get_s3_client():
    """Get boto3 S3 client (only when AWS deployment is enabled)."""
    if not AWS_DEPLOYMENT:
        return None
    try:
        import boto3
        return boto3.client('s3', region_name=AWS_S3_REGION)
    except ImportError:
        print('  [WARN] boto3 not installed. S3 uploads disabled.')
        return None


def upload_pdf_to_s3(local_path, filename, prefix=None):
    """Upload a generated PDF to S3.
    
    Args:
        local_path: Absolute path to the local PDF file.
        filename: Name for the S3 object.
        prefix: S3 key prefix (default: generated_pdfs/).
    
    Returns:
        S3 URL string if successful, or local path if S3 unavailable.
    """
    client = _get_s3_client()
    if not client:
        return local_path

    if prefix is None:
        prefix = AWS_S3_GENERATED_PREFIX

    s3_key = prefix + filename

    try:
        client.upload_file(
            local_path,
            AWS_S3_BUCKET,
            s3_key,
            ExtraArgs={'ContentType': 'application/pdf'}
        )
        print(f'  [OK] PDF uploaded to S3: s3://{AWS_S3_BUCKET}/{s3_key}')
        return f's3://{AWS_S3_BUCKET}/{s3_key}'
    except Exception as e:
        print(f'  [WARN] S3 upload failed: {e}. Using local file.')
        return local_path


def get_s3_download_url(s3_key, expiration=3600):
    """Generate a presigned download URL for an S3 object.
    
    Args:
        s3_key: S3 object key.
        expiration: URL expiry time in seconds (default: 1 hour).
    
    Returns:
        Presigned URL string, or None if S3 unavailable.
    """
    client = _get_s3_client()
    if not client:
        return None

    try:
        url = client.generate_presigned_url(
            'get_object',
            Params={'Bucket': AWS_S3_BUCKET, 'Key': s3_key},
            ExpiresIn=expiration
        )
        return url
    except Exception:
        return None


def upload_exam_pdf_to_s3(local_path, filename):
    """Upload original exam PDF to S3."""
    return upload_pdf_to_s3(local_path, filename, prefix=AWS_S3_UPLOAD_PREFIX)
