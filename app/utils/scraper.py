import httpx
from bs4 import BeautifulSoup
import re
from app.schemas.kanbkam import ProductItem, SearchResponse
from app.config import settings
import logging

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT_SECONDS = 15.0


async def scrape_kanbkam_search(country_code: str, lang: str, query: str) -> SearchResponse:
    url = f"{settings.KANBKAM_BASE_URL}/{country_code}/{lang}/search/l"
    params = {"q": query}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }
    
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
        response = await client.get(url, params=params, headers=headers)
        response.raise_for_status()
        
    soup = BeautifulSoup(response.text, "html.parser")
    products = []
    
    # Kanbkam's usual CSS selectors logic
    items = soup.select(".thumbnail-new")
    
    for item in items:
        try:
            link_tag = item.find("a")
            if not link_tag:
                continue
            link = link_tag.get("href", "")
            if link and link.startswith("/"):
                link = f"{settings.KANBKAM_BASE_URL}{link}"
            
            title_tag = item.find("h3")
            title = title_tag.get_text(strip=True) if title_tag else "Unknown"
            
            price_tag = item.select_one("p span.current-price") or item.select_one("p")
            price_str = price_tag.get_text(strip=True) if price_tag else "0"
            
            # Extract number
            num_matches = re.findall(r"[\d\.]+", price_str.replace(",", ""))
            price = float(num_matches[0]) if num_matches else 0.0
            
            img_tag = item.find("img")
            img_url = None
            if img_tag:
                img_url = img_tag.get("data-src") or img_tag.get("src")
            products.append(ProductItem(
                title=title,
                price=price,
                currency=country_code.upper(),
                link=link,
                image_url=img_url
            ))
        except Exception as e:
            logger.warning("Error parsing item: %s", e)
            continue

    return SearchResponse(
        country=country_code,
        lang=lang,
        query=query,
        total_results=len(products),
        products=products
    )
