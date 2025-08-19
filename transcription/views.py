from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
import json
import time

from .models import TranscriptionTask
from .tasks import process_transcription
from .serializers import TranscriptionTaskSerializer

class TranscribeView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    
    def post(self, request):
        """Start transcription task."""
        audio_file = request.FILES.get('audio')
        audio_url = request.query_params.get('url') or request.data.get('url')
        
        if not audio_file and not audio_url:
            return Response(
                {'error': 'Either audio file or URL must be provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate file format if file is provided
        if audio_file:
            allowed_formats = ['.wav', '.mp3', '.flac']
            file_ext = '.' + audio_file.name.split('.')[-1].lower()
            
            if file_ext not in allowed_formats:
                return Response(
                    {'error': f'Unsupported format. Allowed: {allowed_formats}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Save file temporarily and create task
            # In production, you'd upload to S3 first
            audio_url = f"/tmp/{audio_file.name}"  # Simplified for demo
        
        # Create transcription task
        task = TranscriptionTask.objects.create(
            audio_url=audio_url,
            original_filename=audio_file.name if audio_file else '',
        )
        
        # Start async processing
        process_transcription.delay(str(task.id))
        
        return Response({
            'task_id': str(task.id),
            'status': 'pending',
            'message': 'Transcription started'
        }, status=status.HTTP_202_ACCEPTED)

class TranscribeStreamView(APIView):
    """Stream transcription results via Server-Sent Events."""
    
    def get(self, request, task_id):
        task = get_object_or_404(TranscriptionTask, id=task_id)
        
        def event_stream():
            while True:
                task.refresh_from_db()
                
                if task.status == 'completed':
                    # Send final result
                    serializer = TranscriptionTaskSerializer(task)
                    yield f" {json.dumps(serializer.data)}\n\n"
                    break
                elif task.status == 'failed':
                    yield f" {json.dumps({'error': task.error_message})}\n\n"
                    break
                else:
                    # Send status update
                    yield f" {json.dumps({'status': task.status})}\n\n"
                
                time.sleep(1)  # Poll every second
        
        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['Connection'] = 'keep-alive'
        
        return response

class TranscriptionStatusView(APIView):
    """Get transcription status and results."""
    
    def get(self, request, task_id):
        task = get_object_or_404(TranscriptionTask, id=task_id)
        serializer = TranscriptionTaskSerializer(task)
        return Response(serializer.data)
