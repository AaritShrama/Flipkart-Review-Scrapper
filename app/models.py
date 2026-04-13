from pydantic import BaseModel
from typing import List, Optional

class Review(BaseModel):
    rating: int
    title: str
    body: str
    date: Optional[str] = None

class SummaryResponse(BaseModel):
    product_name: str
    pros: List[str]
    cons: List[str]
    sentiment_score: float  
    overall_verdict: str