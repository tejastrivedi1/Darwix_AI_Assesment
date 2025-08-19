# Django AI Microservice

A Django-based microservice that provides audio transcription with speaker diarization (Feature A) and AI blog post title/meta/keyword suggestions (Feature B), designed for easy containerized deployment and modern developer experience.

## Features

### Feature A: Audio Transcription with Diarization
- Supports WAV, MP3, and FLAC uploads (up to 120 minutes or via presigned URL)
- Detects primary ISO-639-1 language and handles mixed segments where possible
- Returns per-word word-level timestamps, speaker label per word, and confidence score
- Tracks individual speaker durations
- Persists transcript and metadata in PostgreSQL
- Stores original audio to S3/MinIO
- Async transcription with immediate task ID
- Partial result streaming via Server-Sent Events
- Health checks for dependencies

### Feature B: Blog Title & Metadata Suggestions
- Receives blog post body in Markdown
- Returns: three high-quality titles (under 60 chars), SEO meta description (~155 chars), concise slug (≤8 tokens), and five suggested keywords
- Uses semantic embedding and closest-match from SQLite-powered title corpus
- Refines/re-ranks suggestions via LLM (OpenAI GPT-4o or equivalent)
- Optional tone: formal, casual, or clickbait
- Predicts serp_score using XGBoost model

### Additional System Features
- JWT Bearer-auth required for all endpoints
- 30 requests/minute per user (Redis-based rate limit)
- OpenAPI 3.1 schema via drf-spectacular
- Health check endpoint (`/healthz`) validates Postgres, Redis, S3
- Structured JSON logging (Loguru)
- Extensive test suite and CI/CD pipeline

## Setup

### Prerequisites
- Docker & Docker Compose
- API keys:
    - OpenAI API Key for GPT-4o
    - Hugging Face token (pyannote.audio segmentation/diarization)
- System: Python 3.11 (optional for local), Git

### API Keys and Environment
Copy `.env.example` to `.env` and fill in your credentials.

### Quick Start

1. **Clone the repository**  
    `git clone <repo_url> && cd darwix-ai-microservice`

2. **Configure environment**  
    `cp .env.example .env` and edit as needed

3. **Start services**  
    `make dev-up`  
    Or `docker-compose up -d`

4. **Run initial migrations**  
    `docker-compose exec web python manage.py migrate`

5. **Generate a JWT for testing:**  
    Use the provided script or any tool.

### Sample API Usage

**Transcription (file upload):**
```
curl -X POST http://localhost:8000/api/v1/transcribe/ 
-H “Authorization: Bearer ” 
-F “audio=@sample_data/sample.wav”
```
Returns: `{ "task_id": "...", "status": "pending", ... }`

**Transcription (presigned URL):**
```
curl -X POST “http://localhost:8000/api/v1/transcribe/?url=” 
-H “Authorization: Bearer ”
```

**Stream results:**
```
curl -N -H “Authorization: Bearer ” 
http://localhost:8000/api/v1/transcribe/<task_id>/stream/
```

**Blog assistant:**
```
curl -X POST http://localhost:8000/api/v1/blog/suggest/ 
-H “Authorization: Bearer ” 
-H “Content-Type: application/json” 
-d ‘{“body_markdown”: “# Title …”, “tone”: “formal”}’
```

Returns:  
`{ "titles": [...], "meta_description": "...", "slug": "...", "keywords": [...], "serp_score": ... }`

## Deployment and DevOps

- **Docker Compose** launches Django, Postgres, Redis, MinIO/S3
- Multi-stage Dockerfile (final image <200MB)
- Makefile includes:  
  `make dev-up`, `make ingest-sample`, `make e2e`, `make test`, `make lint`, `make migrate`
- Continuous integration via GitHub Actions (ruff, mypy, pytest ≥80% coverage, image build/push)
- Health checks at `/healthz`
- OpenAPI docs at `/api/docs` and `/api/schema`

## Known Trade-offs
- Only Whisper "large" model stable across all environments (use "large-v3" only if environment supports)
- Rate limiting is Redis-dependent
- LLM settings tunable via environment/tone param

## Sample Assets
- Place multilingual audio and blog markdown in `sample_data/`

## License
MIT License

---

For environment variables, troubleshooting, CI/CD, JWT sample generation, or further details, see comments in the code, `.env.example`, or additional developer documentation.
