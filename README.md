# myscrapper

FastAPI scraper for Kanbkam search results.

## No-Redis version

This is the default version and is ready for Render with `render.yaml`.

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Render deployment

Use `render.yaml` as the Render Blueprint. The service installs `requirements.txt` and starts with:

```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```
