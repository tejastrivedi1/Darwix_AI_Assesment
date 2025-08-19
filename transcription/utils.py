import boto3
from django.conf import settings
from pathlib import Path
from loguru import logger

def upload_to_s3(file_path: Path, key: str) -> str:
    """Upload file to S3 and return the URL."""
    try:
        s3_client = boto3.client(
            's3',
            endpoint_url=settings.AWS_S3_ENDPOINT_URL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        )
        
        s3_client.upload_file(
            str(file_path),
            settings.AWS_STORAGE_BUCKET_NAME,
            key
        )
        
        # Return the URL
        return f"{settings.AWS_S3_ENDPOINT_URL}/{settings.AWS_STORAGE_BUCKET_NAME}/{key}"
        
    except Exception as e:
        logger.error(f"Failed to upload to S3: {e}")
        raise