import pytest
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock

class TestTranscriptionAPI(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Bearer test-token')
    
    @patch('transcription.tasks.process_transcription.delay')
    def test_transcribe_with_url(self, mock_task):
        """Test transcription with audio URL."""
        from transcription.models import TranscriptionTask
        
        mock_task.return_value = MagicMock()
        
        response = self.client.post('/api/v1/transcribe/', {
            'url': 'https://example.com/audio.wav'
        })
        
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertIn('task_id', response.data)
        mock_task.assert_called_once()
    
    def test_transcribe_without_input(self):
        """Test transcription without audio file or URL."""
        response = self.client.post('/api/v1/transcribe/', {})
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

class TestTranscriptionService(TestCase):
    def setUp(self):
        from transcription.services import TranscriptionService
        self.service = TranscriptionService()
    
    @patch('whisper.load_model')
    def test_service_initialization(self, mock_whisper):
        """Test service initializes correctly."""
        from transcription.services import TranscriptionService
        
        mock_whisper.return_value = MagicMock()
        service = TranscriptionService()
        self.assertIsNotNone(service)