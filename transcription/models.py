from django.db import models
import uuid

class TranscriptionTask(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    audio_url = models.URLField(max_length=500)
    original_filename = models.CharField(max_length=255, blank=True)
    language = models.CharField(max_length=10, blank=True)
    duration_sec = models.FloatField(null=True, blank=True)
    confidence = models.FloatField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']

class Speaker(models.Model):
    task = models.ForeignKey(TranscriptionTask, on_delete=models.CASCADE, related_name='speakers')
    speaker_id = models.CharField(max_length=50)  # speaker_1, speaker_2, etc.
    total_sec = models.FloatField()
    
    class Meta:
        unique_together = ['task', 'speaker_id']

class TranscriptWord(models.Model):
    task = models.ForeignKey(TranscriptionTask, on_delete=models.CASCADE, related_name='transcript')
    word = models.CharField(max_length=100)
    start = models.FloatField()
    end = models.FloatField()
    speaker = models.CharField(max_length=50)
    confidence = models.FloatField(null=True, blank=True)
    
    class Meta:
        ordering = ['start']
