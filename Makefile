.PHONY: setup install test lint clean build run-api run-webhook run-dashboard docker-up docker-down backup restore help

PROJECT_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))

help:
	@echo "LeadGen Agency — Make Commands"
	@echo "==============================="
	@echo "setup          Full setup: dirs, env, deps, sample data"
	@echo "install        Install Python dependencies"
	@echo "test           Run all unit tests"
	@echo "lint           Lint Python scripts"
	@echo "build          Build pip package"
	@echo "clean          Clean caches and temp files"
	@echo "run-api        Start REST API server (port 5000)"
	@echo "run-webhook    Start webhook server (port 8080)"
	@echo "run-dashboard  Open HTML dashboard in browser"
	@echo "docker-up      Start all Docker services"
	@echo "docker-down    Stop all Docker services"
	@echo "backup         Create data backup"
	@echo "restore        Restore data from backup"
	@echo "demo           Generate sample data and show pipeline"

setup:
	cd $(PROJECT_DIR) && python setup.py

install:
	cd $(PROJECT_DIR) && pip install -r requirements.txt
	cd $(PROJECT_DIR) && pip install -e .

test:
	cd $(PROJECT_DIR) && cd tests && python run_tests.py

lint:
	cd $(PROJECT_DIR) && pip install flake8 2>/dev/null; flake8 scripts/ --count --select=E9,F63,F7,F82 --show-source --statistics

build:
	cd $(PROJECT_DIR) && pip install build && python -m build

clean:
	cd $(PROJECT_DIR) && find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; \
		find . -type f -name "*.pyc" -delete 2>/dev/null; \
		rm -rf .venv build dist *.egg-info 2>/dev/null; \
		echo "Clean complete"

run-api:
	cd $(PROJECT_DIR) && python api/server.py

run-webhook:
	cd $(PROJECT_DIR) && python scripts/webhook_server.py --port 8080

run-dashboard:
	cd $(PROJECT_DIR) && python -c "import webbrowser; webbrowser.open('file://$(abspath dashboard/index.html)')"

docker-up:
	cd $(PROJECT_DIR) && docker-compose up -d

docker-down:
	cd $(PROJECT_DIR) && docker-compose down

backup:
	cd $(PROJECT_DIR) && python scripts/backup.py backup

restore:
	@echo "Usage: make restore INPUT=path/to/backup.zip"
	cd $(PROJECT_DIR) && python scripts/backup.py restore --input $(INPUT)

demo:
	cd $(PROJECT_DIR) && python scripts/sample_data_generator.py --all --client "DemoClient"
	cd $(PROJECT_DIR) && python scripts/leadgen.py pipeline
