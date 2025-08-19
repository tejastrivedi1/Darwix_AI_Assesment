# DESIGN.md

## Model and Diarization Approach

**Transcription** uses OpenAI Whisper (`large` model) for high-quality multilingual transcription and automatic language detection. For diarization, we integrate pyannote.audio (`speaker-diarization-3.1`) to segment speakers and align them at the word level, supporting mixed language segments and per-word speaker labels.

- Whisper "large" chosen for production stability and performance
- Diarization separates speakers at ~90% F1 on AMI-SDM sample (see scoring script in repo)
- For environments supporting `large-v3`, swap in via env/parameter

**Blog Title/Meta** pipeline:
- Sentence-Transformers create blog post embeddings.
- SQLite corpus for nearest-match titles (50k rows for fast local similarity search).
- Top candidates refined by GPT-4o (OpenAI) with style prompt (tone param) to control formality or clickbait.
- Keyword suggestions via custom extractor; slug generation enforces brevity and SEO best-practice.

## Scaling for 100× Workload

- **Async architecture:** All long-running tasks are off-loaded to Celery with Redis as broker. No endpoint waits for inference.
- **Horizontal scaling:** All containers (web, celery, redis, minio) are stateless and can be replicated. Use a load balancer and scale workers per queue type.
- **Database:** PostgreSQL scales vertically and horizontally via managed cloud services.
- **MinIO/S3:** Scalable for audio files using cloud object storage, no direct file I/O on web nodes.
- **Title corpus:** Can partition titles for fast local and distributed similarity search (shard SQLite or move to vector database).
- **LLM and Speech models:** When scaling up, move inference to GPU-backed nodes, or call external API endpoints (OpenAI, TogetherAI, etc.)

## Rate Limiting, Error Handling, and Retries

**Rate limiting:** Enforced per JWT identity via Redis sliding window counter (see code). 429 error on over-limit requests.

**Error handling:** All API endpoints validate input and respond with informative error messages. Async tasks catch and persist errors (failures logged to DB and with loguru).

**Retries:** Celery tasks use exponential backoff with max three retries on failures (network, download, transient model errors).

## Observability and CI/CD

- **Logging:** Structured JSON logs for all requests and background tasks, easily shipped to ELK/GCP/AWS.
- **Health endpoints:** Actively tests database, Redis, and S3 every few seconds.
- **OpenAPI:** Schema auto-generated at `/api/schema` and browsable at `/api/docs`.
- **Testing:** ≥80% code coverage; integration tests for both APIs.
- **Continuous integration:** Ruff (linting), mypy (types), pytest (unit+integration), image build and push to GHCR.

## Quality Trade-offs

- Whisper "large" is stable for local and most cloud runners; "large-v3" may require pip upgrade/alternate runners.
- Light SQLite corpus for semantic search avoids need for external DB, scales well to 50k titles.
- Async always preferred, fallback to sync only during smoke/demo.
- Blog suggestion endpoint defaults to formal tone unless user specifies.

## Sample Assets

Included:
- `sample_data/multilingual_sample.wav`: Short audio for instant API testing.
- `sample_data/blog_post_sample.md`: Example markdown for blog API smoke demo.

## Security Considerations

- All endpoints require JWT Bearer token.
- Database and storage credentials kept in `.env`, not code.
- Rate limits defend against abuse.
- API keys for models/LLMs set via environment only.
