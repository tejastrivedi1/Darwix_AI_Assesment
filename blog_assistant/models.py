from django.db import models
import uuid

class TitleCorpus(models.Model):
    """Pre-built corpus of high-performing titles for similarity matching."""
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=50, blank=True)
    engagement_score = models.FloatField(default=0.0)
    embedding = models.JSONField(null=True, blank=True)  # Store embeddings as JSON
    
    class Meta:
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['engagement_score']),
        ]

class BlogSuggestionTask(models.Model):
    """Track blog suggestion requests for analytics."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    body_hash = models.CharField(max_length=64)  # SHA256 of content
    tone = models.CharField(max_length=20, default='formal')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Results
    suggested_titles = models.JSONField()
    meta_description = models.TextField()
    slug = models.CharField(max_length=200)
    keywords = models.JSONField()
    serp_score = models.FloatField(null=True, blank=True)
