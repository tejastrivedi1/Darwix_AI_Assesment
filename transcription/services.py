import whisper
import torch
import tempfile
import requests
from pathlib import Path
from loguru import logger
from pyannote.audio import Pipeline
from typing import Dict, List, Any
import librosa
import os

class TranscriptionService:
    def __init__(self):
        # Initialize Whisper model
        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.whisper_model = whisper.load_model("large", device=device)
        
        # Initialize speaker diarization pipeline
        self.diarization_pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=os.getenv('HUGGINGFACE_TOKEN')
        ).to(torch.device(device))
    
    def download_audio(self, url: str) -> Path:
        """Download audio from URL to temporary file."""
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        # Create temporary file with appropriate extension
        suffix = Path(url).suffix or '.wav'
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        
        for chunk in response.iter_content(chunk_size=8192):
            temp_file.write(chunk)
        
        temp_file.close()
        return Path(temp_file.name)
    
    def validate_audio(self, audio_path: Path) -> Dict[str, Any]:
        """Validate audio file and extract basic info."""
        try:
            # Load audio with librosa to get duration
            y, sr = librosa.load(str(audio_path), sr=None)
            duration = len(y) / sr
            
            # Check duration limit (120 minutes = 7200 seconds)
            if duration > 7200:
                raise ValueError(f"Audio duration {duration:.1f}s exceeds 120 minutes limit")
            
            return {
                'duration': duration,
                'sample_rate': sr,
                'valid': True
            }
        except Exception as e:
            logger.error(f"Audio validation failed: {e}")
            return {'valid': False, 'error': str(e)}
    
    def transcribe_audio(self, audio_path: Path) -> Dict[str, Any]:
        """Transcribe audio using Whisper."""
        try:
            result = self.whisper_model.transcribe(
                str(audio_path),
                word_timestamps=True,
                task="transcribe"
            )
            
            return {
                'text': result['text'],
                'language': result['language'],
                'segments': result['segments'],
                'words': [
                    {
                        'word': word['word'],
                        'start': word['start'],
                        'end': word['end'],
                        'probability': word.get('probability', 0.0)
                    }
                    for segment in result['segments']
                    for word in segment.get('words', [])
                ]
            }
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise
    
    def diarize_audio(self, audio_path: Path) -> Dict[str, Any]:
        """Perform speaker diarization."""
        try:
            diarization = self.diarization_pipeline(str(audio_path))
            
            speakers = {}
            speaker_segments = []
            
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                speaker_id = f"speaker_{len(speakers) + 1}" if speaker not in speakers else speakers[speaker]
                if speaker not in speakers:
                    speakers[speaker] = speaker_id
                
                speaker_segments.append({
                    'start': turn.start,
                    'end': turn.end,
                    'speaker': speaker_id
                })
            
            return {
                'segments': speaker_segments,
                'speakers': list(speakers.values())
            }
        except Exception as e:
            logger.error(f"Diarization failed: {e}")
            raise
    
    def align_transcription_with_speakers(self, transcription: Dict, diarization: Dict) -> Dict[str, Any]:
        """Align transcription words with speaker segments."""
        words = transcription['words']
        speaker_segments = diarization['segments']
        
        # Assign speakers to words based on timestamp overlap
        for word in words:
            word_start = word['start']
            word_end = word['end']
            
            # Find overlapping speaker segment
            assigned_speaker = "speaker_unknown"
            max_overlap = 0
            
            for segment in speaker_segments:
                seg_start = segment['start']
                seg_end = segment['end']
                
                # Calculate overlap
                overlap_start = max(word_start, seg_start)
                overlap_end = min(word_end, seg_end)
                overlap = max(0, overlap_end - overlap_start)
                
                if overlap > max_overlap:
                    max_overlap = overlap
                    assigned_speaker = segment['speaker']
            
            word['speaker'] = assigned_speaker
        
        # Calculate speaker statistics
        speaker_stats = {}
        for speaker in diarization['speakers']:
            total_time = sum(
                seg['end'] - seg['start'] 
                for seg in speaker_segments 
                if seg['speaker'] == speaker
            )
            speaker_stats[speaker] = {'total_sec': total_time}
        
        return {
            'language': transcription['language'],
            'words': words,
            'speakers': speaker_stats,
            'confidence': sum(w.get('probability', 0) for w in words) / len(words) if words else 0.0
        }
    
    def process_audio_file(self, audio_path: Path) -> Dict[str, Any]:
        """Main processing pipeline."""
        # Validate audio
        validation = self.validate_audio(audio_path)
        if not validation['valid']:
            raise ValueError(validation['error'])
        
        # Transcribe
        transcription = self.transcribe_audio(audio_path)
        
        # Diarize
        diarization = self.diarize_audio(audio_path)
        
        # Align results
        final_result = self.align_transcription_with_speakers(transcription, diarization)
        final_result['duration_sec'] = validation['duration']
        
        return final_result
