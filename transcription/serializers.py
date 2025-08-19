from rest_framework import serializers
from .models import TranscriptionTask, TranscriptWord, Speaker

class TranscriptWordSerializer(serializers.ModelSerializer):
    class Meta:
        model = TranscriptWord
        fields = ['word', 'start', 'end', 'speaker', 'confidence']

class SpeakerSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source='speaker_id')
    
    class Meta:
        model = Speaker
        fields = ['id', 'total_sec']

class TranscriptionTaskSerializer(serializers.ModelSerializer):
    transcript = TranscriptWordSerializer(many=True, read_only=True)
    speakers = SpeakerSerializer(many=True, read_only=True)
    
    class Meta:
        model = TranscriptionTask
        fields = [
            'id', 'status', 'language', 'duration_sec',
            'confidence', 'transcript', 'speakers',
            'created_at', 'completed_at', 'error_message'
        ]
