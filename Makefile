# CH selects chapters by number (CH=05). Default: all of them.
CH ?= [0-9][0-9]

.PHONY: test test-llm outputs

test:
	uv run pytest -m "not llm"

test-llm:
	uv run pytest -m llm

# Snippets run from their chapter directory, the way readers run them.
outputs:
	@for f in chapters/$(CH)-*/code/[0-9]*.py; do [ -e "$$f" ] || continue; echo "$$f"; \
	  d=$${f%/code/*}; n=$$(basename "$$f" .py); (cd "$$d" && uv run python "code/$$n.py" > "code/$$n.out.txt" 2>&1); done
