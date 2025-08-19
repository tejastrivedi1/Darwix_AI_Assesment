.PHONY: dev-up dev-down ingest-sample e2e test lint clean

# Development commands
dev-up:
	@echo "Starting development environment..."
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	sleep 10
	docker-compose exec web python manage.py migrate
	docker-compose exec web python manage.py collectstatic --noinput
	@echo "Development environment ready at http://localhost:8000"

dev-down:
	@echo "Stopping development environment..."
	docker-compose down

dev-logs:
	docker-compose logs -f web

# Database operations
migrate:
	docker-compose exec web python manage.py makemigrations
	docker-compose exec web python manage.py migrate

superuser:
	docker-compose exec web python manage.py createsuperuser

# Testing
test:
	docker-compose exec web python -m pytest tests/ -v --cov=. --cov-report=term-missing

test-integration:
	docker-compose exec web python -m pytest tests/integration/ -v

# Code quality
lint:
	ruff check .
	black --check .
	mypy src/

format:
	black .
	ruff check . --fix

# Sample data ingestion
ingest-sample:
	@echo "Testing transcription API..."
	curl -X POST http://localhost:8000/api/v1/transcribe/ \
		-H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ1c2VyX2lkIjoxfQ.example" \
		-F "audio=@sample_data/sample.wav"
	
	@echo "Testing blog assistant API..."
	curl -X POST http://localhost:8000/api/v1/blog/suggest/ \
		-H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ1c2VyX2lkIjoxfQ.example" \
		-H "Content-Type: application/json" \
		-d @sample_data/blog_post.json

# End-to-end testing
e2e: dev-up
	@echo "Running end-to-end tests..."
	sleep 15  # Wait for services to be fully ready
	python -m pytest tests/e2e/ -v
	@echo "E2E tests completed"

# Cleanup
clean:
	docker-compose down -v
	docker system prune -f
	docker volume prune -f

# Production build
build:
	docker build -t darwix-ai-microservice:latest .

# Help
help:
	@echo "Available commands:"
	@echo "  dev-up       - Start development environment"
	@echo "  dev-down     - Stop development environment" 
	@echo "  test         - Run unit tests"
	@echo "  lint         - Run code quality checks"
	@echo "  ingest-sample - Test APIs with sample data"
	@echo "  e2e          - Run end-to-end tests"
	@echo "  clean        - Clean up Docker resources"
