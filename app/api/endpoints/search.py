from fastapi import APIRouter, HTTPException, Body, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.schemas.kanbkam import SearchResponse, SearchRequest
from app.utils.scraper import scrape_kanbkam_search
import logging
import httpx

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def test_ui(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.post("/search", response_model=SearchResponse)
async def search_kanbkam(request: SearchRequest = Body(...)):
    country_code = request.country_code.lower()
    lang = request.lang.lower()
    query = request.q.strip()

    valid_countries = ["sa", "ae", "kw", "eg"]
    if country_code not in valid_countries:
        raise HTTPException(status_code=400, detail=f"Invalid country. Must be one of {valid_countries}")
        
    valid_langs = ["en", "ar"]
    if lang not in valid_langs:
        raise HTTPException(status_code=400, detail=f"Invalid custom lang. Must be one of {valid_langs}")

    if not query:
        raise HTTPException(status_code=400, detail="Search query cannot be empty")

    try:
        logger.info("Scraping Kanbkam for query '%s' (%s/%s)", query, country_code, lang)
        return await scrape_kanbkam_search(country_code, lang, query)
    except httpx.HTTPError as he:
        logger.error("HTTP error during scrape: %s", he)
        raise HTTPException(status_code=502, detail="Gateway error from Kanbkam servers")
    except Exception as e:
        logger.error("General scraping error: %s", e)
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")
