import io
import os
import replicate
from rembg import remove
from PIL import Image
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

# -------------------------
# Supabase setup
# -------------------------
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

BUCKET_NAME = "uploads"


# -------------------------
# Prompt
# -------------------------
PROMPT_TEMPLATE = """
Professional ecommerce ghost mannequin product photography.

The garment should appear worn by an invisible mannequin.

Preserve exactly:
- color
- fabric
- stitching
- shape
- branding

The garment must remain identical to the source image.

White studio background.

No human model.
No extra garments.
No accessories.

Create realistic volume and shape as if worn.
"""


# -------------------------
# Background removal (unchanged logic)
# -------------------------
def remove_background_bytes(input_bytes: bytes) -> bytes:
    cutout = remove(input_bytes)

    if not cutout:
        raise ValueError("Background removal failed")

    return cutout


# -------------------------
# Upload helper
# -------------------------
def upload_to_supabase(file_bytes: bytes, filename: str, content_type: str):
    supabase.storage.from_(BUCKET_NAME).upload(
        filename,
        file_bytes,
        file_options={"content-type": content_type}
    )

    return supabase.storage.from_(BUCKET_NAME).get_public_url(filename)


# -------------------------
# AI generation (FIXED)
# -------------------------
def generate_ai_clothing_image(image_url: str):
    """
    IMPORTANT:
    Replicate model expects a PUBLIC URL, not a file object.
    """

    output = replicate.run(
        "xai/grok-imagine-image",
        input={
            "image": image_url,
            "prompt": PROMPT_TEMPLATE
        }
    )

    return output  # usually a URL or list of URLs


# -------------------------
# FULL PIPELINE (recommended)
# -------------------------
def process_clothing_image(file_bytes: bytes, file_id: str):
    """
    1. remove background
    2. upload original
    3. upload processed
    4. return both URLs
    """

    # -------------------------
    # Original upload
    # -------------------------
    original_url = upload_to_supabase(
        file_bytes,
        f"{file_id}_original.png",
        "image/png"
    )

    # -------------------------
    # Background removal
    # -------------------------
    processed_bytes = remove_background_bytes(file_bytes)

    processed_url = upload_to_supabase(
        processed_bytes,
        f"{file_id}_nobg.png",
        "image/png"
    )

    # -------------------------
    # AI generation
    # -------------------------
    ai_output = generate_ai_clothing_image(processed_url)

    return {
        "original_url": original_url,
        "processed_url": processed_url,
        "ai_output": ai_output
    }