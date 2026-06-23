from pydantic import BaseModel
from typing import Optional


class ClothingItemCreate(BaseModel):
    name: Optional[str] = None
    category: str
    color: Optional[str] = None
    season: Optional[str] = None
    image_url: str
    ai_image_url: Optional[str] = None  

class ClothingItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    color: Optional[str] = None
    season: Optional[str] = None
    image_url: Optional[str] = None
    ai_image_url: Optional[str] = None  


class ClothingItemResponse(BaseModel):
    id: int
    name: str
    category: str
    color: str
    season: str
    image_url: str
    ai_image_url: str

    class Config:
        from_attributes = True