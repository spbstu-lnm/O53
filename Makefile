PYTHON ?= python3

.PHONY: install test run clean
install:
	$(PYTHON) -m pip install -e .

test:
	$(PYTHON) -m pytest -q

run:
	$(PYTHON) -m myvim $(FILE)

clean:
	rm -rf build dist *.egg-info .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f \( -name '*.so' -o -name '*.pyd' \) -delete
