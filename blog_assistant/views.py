from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.throttling import UserRateThrottle
import hashlib

from common.authentication import JWTAuthentication
from .models import BlogSuggestionTask
from .services import BlogAssistantService
from .serializers import BlogSuggestionSerializer

class BlogSuggestView(APIView):
    authentication_classes = [JWTAuthentication]
    throttle_classes = [UserRateThrottle]
    
    def post(self, request):
        """Generate blog title and metadata suggestions."""
        body_markdown = request.data.get('body_markdown')
        tone = request.data.get('tone', 'formal')
        
        if not body_markdown:
            return Response(
                {'error': 'body_markdown is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tone not in ['formal', 'casual', 'clickbait']:
            return Response(
                {'error': 'tone must be one of: formal, casual, clickbait'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Process the content
            service = BlogAssistantService()
            suggestions = service.process_blog_content(body_markdown, tone)
            
            # Create task record for analytics
            body_hash = hashlib.sha256(body_markdown.encode()).hexdigest()
            task = BlogSuggestionTask.objects.create(
                body_hash=body_hash,
                tone=tone,
                suggested_titles=suggestions['titles'],
                meta_description=suggestions['meta_description'],
                slug=suggestions['slug'],
                keywords=suggestions['keywords'],
                serp_score=suggestions['serp_score']
            )
            
            # Return suggestions
            return Response({
                'task_id': str(task.id),
                'titles': suggestions['titles'],
                'meta_description': suggestions['meta_description'],
                'slug': suggestions['slug'],
                'keywords': suggestions['keywords'],
                'serp_score': suggestions['serp_score']
            })
            
        except Exception as e:
            return Response(
                {'error': f'Processing failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
