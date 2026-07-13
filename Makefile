.PHONY: setup run test lint freeze

setup:
	python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt

run:
	.venv/bin/uvicorn app.main:app --reload

test:
	.venv/bin/python -m pytest

lint:
	.venv/bin/python -m py_compile app/main.py app/schemas.py app/services/chunker.py app/services/embeddings.py app/services/llm.py app/services/rag.py app/services/vector_store.py

freeze:
	.venv/bin/python -m pip freeze > requirements.lock.txt
