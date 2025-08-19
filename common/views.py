from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import connections
from django.core.cache import cache
import boto3
import os

class HealthCheckView(APIView):
    """Health check endpoint that verifies all dependencies."""
    
    def get(self, request):
        health_status = {
            'status': 'healthy',
            'checks': {}
        }
        
        overall_healthy = True
        
        # Check PostgreSQL
        try:
            connections['default'].ensure_connection()
            health_status['checks']['postgres'] = 'healthy'
        except Exception as e:
            health_status['checks']['postgres'] = f'unhealthy: {str(e)}'
            overall_healthy = False
        
        # Check Redis
        try:
            cache.set('health_check', 'ok', timeout=10)
            cache.get('health_check')
            health_status['checks']['redis'] = 'healthy'
        except Exception as e:
            health_status['checks']['redis'] = f'unhealthy: {str(e)}'
            overall_healthy = False
        
        # Check S3/MinIO
        try:
            s3_client = boto3.client(
                's3',
                endpoint_url=os.getenv('AWS_S3_ENDPOINT_URL'),
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
            )
            s3_client.head_bucket(Bucket=os.getenv('AWS_STORAGE_BUCKET_NAME'))
            health_status['checks']['s3'] = 'healthy'
        except Exception as e:
            health_status['checks']['s3'] = f'unhealthy: {str(e)}'
            overall_healthy = False
        
        if not overall_healthy:
            health_status['status'] = 'unhealthy'
            return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        
        return Response(health_status)
