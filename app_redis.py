from contextlib import asynccontextmanager
import logging

import httpx
from fastapi import APIRouter, Body, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.cors import CORSMiddleware

from app.schemas.kanbkam import SearchRequest, SearchResponse
from app.utils.redis.redis import close_redis, get_cached_json, init_redis, set_cached_json
from app.utils.scraper import scrape_kanbkam_search

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 86400
VALID_COUNTRIES = {"sa", "ae", "kw", "eg"}
VALID_LANGS = {"en", "ar"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and close Redis while allowing the API to run if Redis is unavailable."""
    await init_redis()
    yield
    await close_redis()


app = FastAPI(title="Kanbkam Scraper API - Redis", lifespan=lifespan)
router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def test_ui(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.post("/search", response_model=SearchResponse)
async def search_kanbkam(request: SearchRequest = Body(...)):
    country_code = request.country_code.lower()
    lang = request.lang.lower()
    query = request.q.strip()

    if country_code not in VALID_COUNTRIES:
        raise HTTPException(status_code=400, detail=f"Invalid country. Must be one of {sorted(VALID_COUNTRIES)}")

    if lang not in VALID_LANGS:
        raise HTTPException(status_code=400, detail=f"Invalid custom lang. Must be one of {sorted(VALID_LANGS)}")

    if not query:
        raise HTTPException(status_code=400, detail="Search query cannot be empty")

    cache_key = f"kanbkam_search:{country_code}:{lang}:{query.lower()}"

    try:
        cached_data = await get_cached_json(cache_key)
        if cached_data:
            logger.info("Cache hit for key: %s", cache_key)
            return SearchResponse(**cached_data)
    except Exception as cache_error:
        logger.warning("Failed to retrieve from cache: %s", cache_error)

    try:
        logger.info("Scraping Kanbkam for query '%s' (%s/%s)", query, country_code, lang)
        response_model = await scrape_kanbkam_search(country_code, lang, query)

        try:
            await set_cached_json(cache_key, response_model.model_dump(), ttl=CACHE_TTL_SECONDS)
        except Exception as cache_set_error:
            logger.warning("Failed to set cache: %s", cache_set_error)

        return response_model
    except httpx.HTTPError as http_error:
        logger.error("HTTP error during scrape: %s", http_error)
        raise HTTPException(status_code=502, detail="Gateway error from Kanbkam servers")
    except Exception as exc:
        logger.error("General scraping error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(exc)}")


app.include_router(router, tags=["kanbkam"])
