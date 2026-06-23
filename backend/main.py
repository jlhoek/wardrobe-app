import os
import uuid

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import SessionLocal, engine, Base
from models import ClothingItem
from schemas import ClothingItemUpdate

from supabase import create_client
from dotenv import load_dotenv

from utils.image_processing import remove_background

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI()

# -------------------------
# CORS
# -------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# Supabase setup
# -------------------------
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

BUCKET_NAME = "uploads"

# -------------------------
# Helper: upload file
# -------------------------
def upload_to_supabase(file_bytes: bytes, filename: str, content_type: str):
    supabase.storage.from_(BUCKET_NAME).upload(
        filename,
        file_bytes,
        file_options={"content-type": content_type}
    )

    public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(filename)

    return public_url


# -------------------------
# Routes
# -------------------------
@app.get("/")
def home():
    return {"message": "Wardrobe API"}


# -------------------------
# CREATE CLOTHING (UPDATED)
# -------------------------
@app.post("/clothing")
def create_clothing(
    name: str = Form(None),
    category: str = Form(...),
    color: str = Form(None),
    season: str = Form(None),
    file: UploadFile = File(...)
):
    db = SessionLocal()

    unique_id = str(uuid.uuid4())
    file_extension = file.filename.split(".")[-1]

    original_filename = f"{unique_id}_original.{file_extension}"
    processed_filename = f"{unique_id}_ai.png"

    # -------------------------
    # 1. Read file into memory
    # -------------------------
    file_bytes = file.file.read()

    # -------------------------
    # 2. Upload ORIGINAL to Supabase
    # -------------------------
    original_url = upload_to_supabase(
        file_bytes,
        original_filename,
        file.content_type
    )

    # -------------------------
    # 3. Remove background locally (still local processing)
    # -------------------------
    processed_path = f"/tmp/{processed_filename}"

    with open(f"/tmp/{original_filename}", "wb") as f:
        f.write(file_bytes)

    remove_background(
        f"/tmp/{original_filename}",
        processed_path
    )

    # -------------------------
    # 4. Upload processed image
    # -------------------------
    with open(processed_path, "rb") as f:
        processed_bytes = f.read()

    ai_url = upload_to_supabase(
        processed_bytes,
        processed_filename,
        "image/png"
    )

    # -------------------------
    # 5. Save DB record
    # -------------------------
    clothing = ClothingItem(
        name=name,
        category=category,
        color=color,
        season=season,
        image_url=original_url,
        ai_image_url=ai_url
    )

    db.add(clothing)
    db.commit()
    db.refresh(clothing)
    db.close()

    return clothing


# -------------------------
# READ ALL
# -------------------------
@app.get("/clothing")
def get_all_clothing():
    db = SessionLocal()

    items = db.query(ClothingItem).all()

    db.close()
    return items


# -------------------------
# READ ONE
# -------------------------
@app.get("/clothing/{item_id}")
def get_clothing(item_id: int):
    db = SessionLocal()

    item = db.query(ClothingItem).filter(
        ClothingItem.id == item_id
    ).first()

    db.close()

    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")

    return item


# -------------------------
# DELETE (UPDATED - no local files)
# -------------------------
@app.delete("/clothing/{item_id}")
def delete_clothing(item_id: int):
    db = SessionLocal()

    item = db.query(ClothingItem).filter(
        ClothingItem.id == item_id
    ).first()

    if item is None:
        db.close()
        raise HTTPException(status_code=404, detail="Item not found")

    # OPTIONAL: delete from Supabase storage
    try:
        if item.image_url:
            # extract filename from URL
            original_name = item.image_url.split("/")[-1]
            supabase.storage.from_(BUCKET_NAME).remove([original_name])

        if item.ai_image_url:
            ai_name = item.ai_image_url.split("/")[-1]
            supabase.storage.from_(BUCKET_NAME).remove([ai_name])

    except Exception as e:
        print(f"Supabase delete failed: {e}")

    db.delete(item)
    db.commit()
    db.close()

    return {"message": "Item deleted"}


# -------------------------
# UPDATE (unchanged logic)
# -------------------------
@app.patch("/clothing/{item_id}")
def update_clothing(item_id: int, update_data: ClothingItemUpdate):
    db = SessionLocal()

    item = db.query(ClothingItem).filter(
        ClothingItem.id == item_id
    ).first()

    if item is None:
        db.close()
        raise HTTPException(status_code=404, detail="Item not found")

    update_dict = update_data.dict(exclude_unset=True)

    for key, value in update_dict.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    db.close()

    return item