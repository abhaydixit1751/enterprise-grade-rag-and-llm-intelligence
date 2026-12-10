.PHONY: help setup dev dev-backend dev-frontend build test lint clean docker-up docker-down migrate seed

SHELL := /bin/bash

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Initial project setup
	@echo "Setting up Enterprise RAG Platform..."
	@cp -n .env.example .env || true
	@cd apps/api && pip install -r requirements.txt
	@cd apps/web && npm install
	@echo "Setup complete! Run 'make dev' to start development."

dev: ## Start all services (Docker + apps)
	@make docker-up
	@make migrate
	@make dev-apps

dev-apps: ## Start frontend and backend in parallel
	@trap 'kill 0' EXIT; \
	cd apps/api && uvicorn app.main:app --reload --port 8000 & \
	cd apps/web && npm run dev &\
	wait

dev-backend: ## Start only the backend
	cd apps/api && uvicorn app.main:app --reload --port 8000

dev-frontend: ## Start only the frontend
	cd apps/web && npm run dev

dev-worker: ## Start the background worker
	cd apps/worker && python -m app.main

docker-up: ## Start all infrastructure services
	docker-compose up -d postgres redis qdrant kafka zookeeper minio
	@echo "Waiting for services to be ready..."
	@sleep 5

docker-down: ## Stop all Docker services
	docker-compose down

docker-full: ## Start the full Docker stack including apps
	docker-compose up -d

docker-logs: ## Follow Docker logs
	docker-compose logs -f

build: ## Build Docker images
	docker-compose build

migrate: ## Run database migrations
	cd apps/api && alembic upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create NAME="add_users")
	cd apps/api && alembic revision --autogenerate -m "$(NAME)"

seed: ## Seed the database with sample data
	cd apps/api && python -m scripts.seed

test: ## Run all tests
	@make test-backend
	@make test-frontend

test-backend: ## Run backend tests
	cd apps/api && pytest tests/ -v --tb=short

test-frontend: ## Run frontend tests
	cd apps/web && npm run test

test-e2e: ## Run E2E tests
	cd apps/web && npm run test:e2e

lint: ## Lint all code
	@cd apps/api && ruff check . && mypy app/
	@cd apps/web && npm run lint

format: ## Format all code
	@cd apps/api && ruff format . && black .
	@cd apps/web && npm run format

clean: ## Remove build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null; true
	find . -name "*.pyc" -delete 2>/dev/null; true
	cd apps/web && rm -rf .next node_modules 2>/dev/null; true

logs-api: ## Stream API logs
	docker-compose logs -f api

logs-worker: ## Stream worker logs
	docker-compose logs -f worker

health: ## Check service health
	@curl -s http://localhost:8000/health | python -m json.tool

generate-secret: ## Generate a secure random secret key
	@python -c "import secrets; print(secrets.token_hex(64))"
