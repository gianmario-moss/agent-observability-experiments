.PHONY: help install test clean format lint build

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Install package in development mode
	uv pip install -e ".[dev,parquet]"

test: ## Run tests
	uv run pytest tests/ -v

test-cov: ## Run tests with coverage
	uv run pytest tests/ --cov=telemetry_analyzer --cov-report=html --cov-report=term

clean: ## Clean build artifacts
	rm -rf build/ dist/ *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf .pytest_cache .coverage htmlcov/

format: ## Format code with black
	uv run black src/ tests/ examples/

lint: ## Lint code
	uv run flake8 src/ tests/
	uv run mypy src/

build: ## Build distribution packages
	uv build

run-example: ## Run warehouse analysis example
	uv run python examples/example_warehouse_analysis.py

cli-help: ## Show CLI help
	uv run telemetry-analyze --help

check: test lint ## Run tests and linting

.DEFAULT_GOAL := help
