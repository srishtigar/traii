# pipeline.py
"""
Main pipeline (modular + in-memory) — deterministic and filter-aware.
Now supports fabric background selection and optional color tinting.
"""

import io, base64, hashlib, random
from datetime import datetime
import numpy as np, cv2
from PIL import Image, ImageFilter, ImageDraw, ImageFont

from stitch_types import WILCOM_STITCH_COLORS, STITCH_TYPES
from stitch_plan import simulate_thread_texture
from stitch_counter import count_stitches
from fabric_handler import add_fabric_to_stitched_image

# parameters same as original
RESIZE_SCALE = 0.75
MIN_AREA_KEEP = 8
DPI = 96.0
PX_TO_MM = 25.4 / DPI
LEGEND_MARGIN_W = 260
LEGEND_PATCH_W = 32
LEGEND_PATCH_H = 18
LEGEND_PADDING = 12
LEGEND_ITEM_H = 36

def image_to_base64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def ensure_gray_and_resize(path, scale):
    img = Image.open(path).convert("L")
    w, h = img.size
    return img.resize((int(w*scale), int(h*scale)), Image.Resampling.LANCZOS)

def enhance_edges(pil_img):
    us = pil_img.filter(ImageFilter.UnsharpMask(radius=2, percent=160, threshold=1))
    npim = np.array(us)
    grad = cv2.morphologyEx(npim, cv2.MORPH_GRADIENT, np.ones((3,3), np.uint8))
    return cv2.addWeighted(npim, 0.85, grad, 0.6, 0)

def binarize_image(enhanced_np):
    th = cv2.adaptiveThreshold(enhanced_np, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY_INV, 15, 7)
    opened = cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((3,3), np.uint8))
    return cv2.morphologyEx(opened, cv2.MORPH_CLOSE, np.ones((3,3), np.uint8))

def find_contours(mask_np):
    cnts, _ = cv2.findContours(mask_np, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if cnts is None:
        return []
    return [c.reshape(-1,2).astype(int) for c in cnts if abs(cv2.contourArea(c)) >= MIN_AREA_KEEP]

def choose_stitch_type(cnt):
    area = abs(cv2.contourArea(cnt))
    x,y,w,h = cv2.boundingRect(cnt.astype(np.int32))
    width_mm = w * PX_TO_MM
    perimeter = cv2.arcLength(cnt.astype(np.int32), True)
    compactness = (perimeter*perimeter) / (area + 1e-6)
    area_ratio = area / ((w*h) + 1e-6)
    if area_ratio < 0.0003:
        return "Run Stitch"
    elif area_ratio < 0.0007:
        return "Triple Run"
    elif area_ratio < 0.0015 or width_mm <= 12.0:
        return "Satin Fill"
    elif area_ratio < 0.005:
        return "Tatami Fill"
    elif area_ratio < 0.01:
        return "Star Fill"
    elif compactness > 25:
        return "Shading Stitch"
    elif compactness > 15:
        return "Contour Stitch"
    else:
        return "Satin Fill"

def make_vertical_legend(usage, h):
    items = sorted(usage.items(), key=lambda x: x[1], reverse=True)
    legend = Image.new("RGBA", (LEGEND_MARGIN_W, max(h, LEGEND_ITEM_H*max(1,len(items))+2*LEGEND_PADDING)), (255,255,255,255))
    d = ImageDraw.Draw(legend); f = ImageFont.load_default()
    x = LEGEND_PADDING; y = LEGEND_PADDING
    for stype, area in items:
        _, rgb = WILCOM_STITCH_COLORS.get(stype, ("unknown",(120,120,120)))
        d.rectangle([x, y, x+LEGEND_PATCH_W, y+LEGEND_PATCH_H], fill=rgb+(255,), outline=(0,0,0))
        d.text((x+LEGEND_PATCH_W+8, y+2), stype, fill=(0,0,0), font=f)
        y += LEGEND_ITEM_H
    return legend

def run_pipeline(input_path: str, allowed_stitches = None, fabric_type = None, hex_color = None):
    """
    input_path: path to uploaded image (temporary)
    allowed_stitches: None => include all; [] => user explicitly selected none -> return 0
    fabric_type: Name of fabric to use as background (e.g., "chiffon_sunlight", "velvet", "chiffon")
                 None or "none" => no fabric background
    hex_color: Optional hex color code to tint the fabric (e.g., "#FF0000").
    """
    # Explicit: if frontend supplied an empty list -> user selected nothing -> return zero
    if allowed_stitches is not None and len(allowed_stitches) == 0:
        return {"timestamp": datetime.utcnow().isoformat()+"Z",
                "stitches": [], "total_estimated_stitches": 0, "images": {},
                "fabric_used": fabric_type if fabric_type else "None"}

    # Deterministic seed from image content
    with open(input_path, "rb") as f:
        img_bytes = f.read()
    seed = int(hashlib.sha256(img_bytes).hexdigest(), 16) % (10**8)
    rng = random.Random(seed)   # local RNG instance used by stitch_plan

    # 1) preprocess
    pil_gray = ensure_gray_and_resize(input_path, RESIZE_SCALE)
    w, h = pil_gray.size
    enhanced_np = enhance_edges(pil_gray)
    mask = binarize_image(enhanced_np)
    contours = find_contours(mask)

    # 2) flat fill and usage
    flat = Image.new("RGBA", (w,h), (255,255,255,255))
    d = ImageDraw.Draw(flat)
    usage = {}
    for cnt in contours:
        stype = choose_stitch_type(cnt)
        _, rgb = WILCOM_STITCH_COLORS.get(stype, ("unknown",(120,120,120)))
        pts = [tuple(map(int,p)) for p in cnt]
        d.polygon(pts, fill=rgb+(255,))
        usage[stype] = usage.get(stype, 0) + int(abs(cv2.contourArea(cnt)))

    # 3) legend + combine
    legend = make_vertical_legend(usage, h)
    combined = Image.new("RGBA", (w + legend.width, max(h, legend.height)), (255,255,255,255))
    combined.paste(flat, (0,0)); combined.paste(legend, (w,0))

    # 4) thread sim (use local rng)
    stitched, segs = simulate_thread_texture(flat, contours, choose_stitch_type, rng)

    # 5) Apply fabric background if requested
    if fabric_type and fabric_type != "none":
        # Pass the hex_color to the fabric handler
        stitched = add_fabric_to_stitched_image(stitched, fabric_type, hex_color)
    
    stitched_full = Image.new("RGBA", (w + legend.width, max(h, legend.height)), (255,255,255,255))
    stitched_full.paste(stitched, (0,0)); stitched_full.paste(legend, (w,0))

    # 6) counting (respect allowed_stitches)
    counts = count_stitches(segs, allowed_stitches)

    # return data
    background_info = fabric_type
    if hex_color:
        background_info = f"{fabric_type} (Tinted: {hex_color})"
    elif fabric_type is None:
        background_info = "None"
        
    return {
        "timestamp": datetime.utcnow().isoformat()+"Z",
        "stitches": counts["stitches"],
        "total_estimated_stitches": counts["total_estimated_stitches"],
        "fabric_used": background_info,
        "images": {
            "flat_with_legend": image_to_base64(combined),
            "stitched_with_legend": image_to_base64(stitched_full)
        }
    }
