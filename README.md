# BUYME

Index Gumtree.com listings into Meilisearch.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Set the Meilisearch connection details (defaults shown):

```bash
export MEILI_URL="http://127.0.0.1:7700"
export MEILI_API_KEY=""
```

## Index Gumtree listings

```bash
python -m buyme.cli index "mountain bike" --pages 2 --index gumtree
```

## Search Meilisearch

```bash
python -m buyme.cli search "shimano" --index gumtree
```

> Gumtree.com may block automated requests. If you hit errors, try reducing the
> request rate, adjusting headers, or using a network that Gumtree allows.
