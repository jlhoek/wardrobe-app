from sqlalchemy import Column, Integer, String
from database import Base

class ClothingItem(Base):
    __tablename__ = "clothing_items"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=True)

    category = Column(String)
    color = Column(String, nullable=True)
    season = Column(String, nullable=True)

    image_url = Column(String)
    ai_image_url = Column(String, nullable=True)