.PHONY: help setup app preview armory check

help:
	@printf '%s\n' \
	  'Filamech Armor System' \
	  '  make setup    Install locked Python and app dependencies' \
	  '  make app      Bake the web kits, bundle the app and start it on 8797' \
	  '  make preview  Rebundle UI changes and serve previously baked kits' \
	  '  make armory   Build standalone parts and serve Armory, Viewer and Forge on 8791' \
	  '  make check    Rebuild web kits and run both test suites and Coherence'

setup:
	uv sync --frozen
	cd printmytoy && npm ci

app:
	cd printmytoy && npm run dev

preview:
	@test -f printmytoy/public/kits/catalog.json || { echo 'Run make app once to generate kits.'; exit 1; }
	cd printmytoy && npm run bundle && npm run preview

armory:
	uv run --frozen python -m armature build
	uv run --frozen python -m armature view

check:
	uv run --frozen python -m pytest -q
	cd printmytoy && npm run robots && npm run verify
