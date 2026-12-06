.PHONY: install check test lint evaluate experiments serve ask

install:
	python -m pip install -r requirements.txt

lint:
	ruff check .

test:
	python -m pytest -q

# the quality gate used in CI: exits with an error if a metric falls below its floor
evaluate:
	python src/evaluate.py

experiments:
	python src/experiments.py

check: lint test evaluate

serve:
	uvicorn api:app --app-dir src --reload

ask:
	python src/ask.py "$(Q)" --sources
