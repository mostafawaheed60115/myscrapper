from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict

class ProductItem(BaseModel):
    title: str = Field(..., description="The comprehensive title of the product")
    price: float = Field(..., description="The product's current price")
    currency: str = Field(..., description="The currency based on the region")
    link: str = Field(..., description="The definitive URL of the product")
    image_url: Optional[str] = Field(None, description="The URL of the thumbnail, if present")
    merchant: Optional[str] = Field(None, description="The marketplace the product belongs to (e.g., Amazon, X-Cite)")

class SearchResponse(BaseModel):
    country: str = Field(..., description="Country code (e.g., sa, kw)")
    lang: str = Field(..., description="Language (e.g., en, ar)")
    query: str = Field(..., description="The invoked search term")
    total_results: int = Field(0, description="Number of results scraped")
    products: List[ProductItem] = Field(default_factory=list, description="Array of matching products in Kanbkam")

class SearchRequest(BaseModel):
    country_code: str = Field(..., description="Country code, e.g., sa, ae, kw, eg", min_length=2, max_length=2)
    lang: str = Field(..., description="Language code, e.g., en, ar", min_length=2, max_length=2)
    q: str = Field(..., description="Search query")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "country_code": "sa",
                "lang": "en",
                "q": "iphone"
            }
        }
    )
