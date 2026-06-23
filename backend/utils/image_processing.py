import io
import os
import requests
import replicate

from rembg import remove
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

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


def remove_background(input_path: str, output_path: str):

    with open(input_path, "rb") as i:
        input_data = i.read()

    cutout = remove(input_data)

    if not cutout:
        raise ValueError("Background removal failed")

    img = Image.open(io.BytesIO(cutout)).convert("RGBA")
    img.save(output_path, "PNG")


def generate_ai_clothing_image(
    input_image_path: str,
    output_path: str
):

    output = replicate.run(
        "xai/grok-imagine-image",
        input={
            "image": open(input_image_path, "rb"),
            "prompt": PROMPT_TEMPLATE
        }
    )

    with open(output_path, "wb") as f:
        f.write(output.read())

    return output_path