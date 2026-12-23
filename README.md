# Porchlight

A web search for a home. You set priorities, start in one place, and for each priority you set a limit, review the catalog homes that fit, and keep or remove them. When the list is empty, the same limits are offered in a nearby catalog location until you choose one home.

The homes are a fixed exercise catalog (Austin, Round Rock, Denver, Aurora, Chicago, Evanston, Seattle, Bellevue). The model writes a sentence about homes that already matched. It does not invent listings. If `OPENAI_API_KEY` is unset, or a model sentence adds numbers that are not in the facts, the page uses a catalog sentence instead.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=your_key   # optional
export OPENAI_MODEL=gpt-4o-mini  # optional
uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000

## Checks

```bash
python -m unittest discover -s tests
```

Each model pass is appended to `logs/traces.jsonl` with the prompt version.
