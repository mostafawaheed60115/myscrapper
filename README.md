# myscrapper

FastAPI scraper for Kanbkam search results.

## No-Redis version

This is the default version and is ready for Render with `render.yaml`.

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Redis-ready deployment files

`app_redis.py`, `requirements-redis.txt`, and `render.redis.yaml` are included for a Redis-backed deployment. The default app code intentionally does not import or use Redis.
