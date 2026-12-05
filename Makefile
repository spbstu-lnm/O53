PYTHON ?= python3

.PHONY: install test run clean
install:
	$(PYTHON) -m pip install -e .

test:
	$(PYTHON) -m pytest -q

run:
	$(PYTHON) -m myvim $(FILE)

clean:
	rm -rf build *.egg-info src/*.so src/myvim/__pycache__ .pytest_cache
