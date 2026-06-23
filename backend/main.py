import os
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware

from database import SessionLocal, engine, Base
from models import ClothingItem
from schemas import ClothingItemCreate, ClothingItemResponse, ClothingItemUpdate
from typing import Optional

import shutil
import uuid

from utils.image_processing import remove_background

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/uploads",
    StaticFiles(directory="uploads"),
    name="uploads"
)


@app.get("/")
def home():
    return {"message": "Wardrobe API"}


@app.post("/clothing")
def create_clothing(
    name: Optional[str] = Form(None),
    category: str = Form(...),
    color: Optional[str] = Form(None),
    season: Optional[str] = Form(None),
    file: UploadFile = File(...)
):
    db = SessionLocal()

    file_extension = file.filename.split(".")[-1]
    unique_id = str(uuid.uuid4())

    original_filename = f"{unique_id}_original.{file_extension}"
    processed_filename = f"{unique_id}_ai.png"

    original_path = f"uploads/{original_filename}"
    processed_path = f"uploads/{processed_filename}"

    # 1. Save original image
    with open(original_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    remove_background(
        original_path,
        processed_path
    )
    # 2. Generate AI-enhanced image
    ai_url = processed_path

    # 3. Save DB record
    clothing = ClothingItem(
        name=name,
        category=category,
        color=color,
        season=season,
        image_url=original_path,
        ai_image_url=ai_url
    )

    db.add(clothing)
    db.commit()
    db.refresh(clothing)
    db.close()

    return clothing



@app.get("/clothing")
def get_all_clothing():

    db = SessionLocal()

    items = db.query(ClothingItem).all()

    db.close()

    return items


@app.get("/clothing/{item_id}")
def get_clothing(item_id: int):

    db = SessionLocal()

    item = db.query(ClothingItem).filter(
        ClothingItem.id == item_id
    ).first()

    db.close()

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Item not found"
        )

    return item


@app.delete("/clothing/{item_id}")
def delete_clothing(item_id: int):

    db = SessionLocal()

    item = db.query(ClothingItem).filter(
        ClothingItem.id == item_id
    ).first()

    if item is None:
        db.close()

        raise HTTPException(
            status_code=404,
            detail="Item not found"
        )

    # Delete image file if it exists
    try:
        if item.image_url:
            file_path = item.image_url.lstrip("/")

            if os.path.exists(file_path):
                os.remove(file_path)
    except Exception as e:
        print(f"Failed to delete file: {e}")

    db.delete(item)
    db.commit()

    db.close()

    return {
        "message": "Item deleted"
    }

@app.patch("/clothing/{item_id}")
def update_clothing(item_id: int, update_data: ClothingItemUpdate):
    db = SessionLocal()

    item = db.query(ClothingItem).filter(
        ClothingItem.id == item_id
    ).first()

    if item is None:
        db.close()
        raise HTTPException(status_code=404, detail="Item not found")

    # Only update fields that were provided
    update_dict = update_data.dict(exclude_unset=True)

    for key, value in update_dict.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    db.close()

    return item