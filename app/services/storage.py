import boto3
import os
import uuid
from config import Config

def get_r2_client():
    return boto3.client(
        's3',
        endpoint_url=f'https://{Config.R2_ACCOUNT_ID}.r2.cloudflarestorage.com',
        aws_access_key_id=Config.R2_ACCESS_KEY_ID,
        aws_secret_access_key=Config.R2_SECRET_ACCESS_KEY
    )

def upload_detection_image(image_bytes):
    """Uploads a cropped detection image to R2 and returns the public URL."""
    s3_client = get_r2_client()
    filename = f"detections/{uuid.uuid4().hex}.jpg"
    
    s3_client.put_object(
        Bucket=Config.R2_BUCKET_NAME,
        Key=filename,
        Body=image_bytes,
        ContentType='image/jpeg'
    )
    
    return f"{Config.R2_PUBLIC_URL}/{filename}"