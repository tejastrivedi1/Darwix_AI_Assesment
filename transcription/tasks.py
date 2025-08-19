from celery import shared_task
from django.utils import timezone
from loguru import logger
from pathlib import Path
import tempfile
import requests

from .models import TranscriptionTask, TranscriptWord, Speaker
from .services import TranscriptionService
from .utils import upload_to_s3

@shared_task(bind=True)
def process_transcription(self, task_id: str):
    """Process audio transcription asynchronously."""
    try:
        task = TranscriptionTask.objects.get(id=task_id)
        task.status = 'processing'
        task.save()
        
        logger.info(f"Starting transcription for task {task_id}")
        
        # Download audio file
        audio_path = None
        if task.audio_url.startswith('http'):
            # Download from URL
            response = requests.get(task.audio_url, stream=True)
            response.raise_for_status()
            
            suffix = Path(task.audio_url).suffix or '.wav'
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            
            for chunk in response.iter_content(chunk_size=8192):
                temp_file.write(chunk)
            
            temp_file.close()
            audio_path = Path(temp_file.name)
        else:
            audio_path = Path(task.audio_url)
        
        # Process transcription
        service = TranscriptionService()
        result = service.process_audio_file(audio_path)
        
        # Update task with results
        task.language = result['language']
        task.duration_sec = result['duration_sec']
        task.confidence = result['confidence']
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        # Save transcript words
        words_to_create = [
            TranscriptWord(
                task=task,
                word=word['word'],
                start=word['start'],
                end=word['end'],
                speaker=word['speaker'],
                confidence=word.get('probability', 0.0)
            )
            for word in result['words']
        ]
        TranscriptWord.objects.bulk_create(words_to_create)
        
        # Save speaker information
        speakers_to_create = [
            Speaker(
                task=task,
                speaker_id=speaker_id,
                total_sec=stats['total_sec']
            )
            for speaker_id, stats in result['speakers'].items()
        ]
        Speaker.objects.bulk_create(speakers_to_create)
        
        # Upload audio to S3 (optional)
        if audio_path and audio_path.exists():
            s3_url = upload_to_s3(audio_path, f"transcripts/{task_id}/{audio_path.name}")
            task.audio_url = s3_url
            task.save()
            
            # Clean up temporary file
            audio_path.unlink()
        
        logger.info(f"Transcription completed for task {task_id}")
        return {"status": "completed", "task_id": task_id}
        
    except Exception as e:
        logger.error(f"Transcription failed for task {task_id}: {e}")
        
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        
        return {"status": "failed", "task_id": task_id, "error": str(e)}
