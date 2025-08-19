import pytest
from django.test import TestCase
from django.conf import settings
import tempfile
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(db):
    pass

@pytest.fixture(scope='session')
def django_db_setup():
    settings.DATABASES['default'] = {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:'
    }

@pytest.fixture
def sample_audio_file():
    """Create a temporary audio file for testing."""
    # This would create a real audio file in production
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        f.write(b'fake audio content')
        return f.name

@pytest.fixture
def sample_blog_content():
    return """
# Introduction to Machine Learning

Machine learning is a powerful subset of artificial intelligence that enables computers to learn and improve from experience without being explicitly programmed.

## Key Concepts

- **Supervised Learning**: Learning with labeled training data
- **Unsupervised Learning**: Finding patterns in unlabeled data  
- **Neural Networks**: Computing systems inspired by biological neural networks

## Applications

Machine learning has applications in:
1. Image recognition
2. Natural language processing
3. Recommendation systems
4. Autonomous vehicles
"""
