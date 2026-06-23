import io
import os
import requests
import replicate
from pathlib import Path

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

BASE_DIR = Path(__file__).resolve().parent.parent

image_path = BASE_DIR / "uploads" / "Broek_NoBG.png"
print("Path:", image_path)
print("Exists:", image_path.exists())
print("Suffix:", image_path.suffix)


with open(image_path, "rb") as f:
    uploaded = replicate.files.create(f)

print(uploaded.urls["get"])

import requests

file_url = uploaded.urls["get"]

r = requests.get(file_url, stream=True)

print("Content-Type:", r.headers.get("Content-Type"))
print("First bytes:", r.raw.read(10))

# output = replicate.run(
#     "xai/grok-imagine-image",
#     input={
#         "image": uploaded.urls["get"], 
#         "prompt": PROMPT_TEMPLATE
#     }
# )

# print(type(output))
# print(output)