# stitch_plan.py
"""
Thread simulation and stroke generation with realistic stitch patterns.
Modified to integrate stitch_patterns.py while preserving original functionality.
"""

import math
import numpy as np
import cv2
from PIL import Image, ImageDraw
from stitch_types import WILCOM_STITCH_COLORS
from stitch_patterns import apply_stitch_pattern

# Simulation parameters (same as your original)
THREAD_LENGTH_PX = 16
THREAD_JITTER = 1.6
THREAD_DENSITY = 1.0
THREAD_SPACING_PX = 6
THREAD_SHEEN = 0.18

# Toggle between pattern-based and original thread simulation
USE_PATTERN_TEXTURES = True  # Set to False to use original thread simulation


def simulate_thread_texture(flat_img: Image.Image, contours, choose_stitch_type, rng):
    """
    Enhanced version with two modes:
    1. Pattern-based (USE_PATTERN_TEXTURES=True): Uses stitch_patterns.py for realistic textures
    2. Thread-based (USE_PATTERN_TEXTURES=False): Original thread simulation
    
    flat_img: PIL Image
    contours: list of numpy arrays
    choose_stitch_type: function(cnt) -> stitch_type string
    rng: instance of random.Random()
    Returns: (stitched_pil_image, stroke_segments)
    stroke_segments: list of ((sx,sy),(ex,ey), stitch_type)
    """
    if USE_PATTERN_TEXTURES:
        return simulate_with_patterns(flat_img, contours, choose_stitch_type, rng)
    else:
        return simulate_with_threads(flat_img, contours, choose_stitch_type, rng)


def simulate_with_patterns(flat_img: Image.Image, contours, choose_stitch_type, rng):
    """
    New pattern-based rendering using stitch_patterns.py
    """
    w, h = flat_img.size
    # Start with white background instead of copying flat_img
    stitched = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(stitched)
    
    stroke_segments = []
    
    # Fill patterns that need bounding box
    fill_patterns = {
        "Star Fill", "Tatami Fill", "Satin Fill", "Shading Stitch",
        "Straight Fill", "Offset Fill", "Cross Stitch", "Spiral Stitch"
    }
    
    for cnt in contours:
        stype = choose_stitch_type(cnt)
        _, rgb = WILCOM_STITCH_COLORS.get(stype, ("unknown", (120, 120, 120)))
        
        x, y, bbw, bbh = cv2.boundingRect(cnt.astype(np.int32))
        if bbw <= 0 or bbh <= 0:
            continue
        
        # Calculate area for stroke segments
        area = abs(cv2.contourArea(cnt))
        
        # Convert contour to points list
        points = [tuple(map(int, p)) for p in cnt.reshape(-1, 2)]
        
        # Apply pattern based on stitch type
        if stype in fill_patterns:
            # For fill patterns, use bounding box
            bbox = [x, y, x + bbw, y + bbh]
            
            # Create a mask for this contour
            mask = Image.new("L", (w, h), 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.polygon(points, fill=255)
            
            # Create temporary image for pattern
            temp_img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
            temp_img = apply_stitch_pattern(temp_img, stype, bbox, rgb)
            
            # Apply mask to only show pattern inside contour
            stitched.paste(temp_img, (0, 0), mask)
            
            # Generate stroke segments for counting (sample points in fill area)
            num_segments = max(10, int(area * 0.05))
            for _ in range(num_segments):
                sx = rng.randint(x, x + bbw)
                sy = rng.randint(y, y + bbh)
                ex = sx + rng.randint(-5, 5)
                ey = sy + rng.randint(-5, 5)
                stroke_segments.append(((sx, sy), (ex, ey), stype))
        else:
            # For line patterns, use contour points
            if len(points) > 2:
                # Apply the pattern
                apply_stitch_pattern(stitched, stype, points, rgb, width=2)
                
                # Generate stroke segments along the contour
                for i in range(len(points) - 1):
                    sx, sy = points[i]
                    ex, ey = points[i + 1]
                    stroke_segments.append(((sx, sy), (ex, ey), stype))
            else:
                # Fallback for very small contours
                draw.polygon(points, outline=rgb, fill=rgb + (128,))
                if len(points) >= 2:
                    stroke_segments.append((points[0], points[1], stype))
    
    # Apply motion blur for sheen effect (same as original)
    def motion_blur(img_pil: Image.Image, angle_deg: float, size: int = 9) -> Image.Image:
        arr = np.array(img_pil.convert("RGBA")).astype(np.uint8)
        k = np.zeros((size, size), dtype=np.float32)
        c = size // 2
        for i in range(size):
            k[c, i] = 1.0
        M = cv2.getRotationMatrix2D((c, c), angle_deg, 1.0)
        k = cv2.warpAffine(k, M, (size, size))
        if k.sum() == 0:
            k[c, :] = 1.0
        k = k / (k.sum() + 1e-9)
        out = np.zeros_like(arr)
        for ch in range(3):
            out[:, :, ch] = cv2.filter2D(arr[:, :, ch], -1, k)
        out[:, :, 3] = arr[:, :, 3]
        return Image.fromarray(out)
    
    blurred = motion_blur(stitched, angle_deg=45.0, size=9)
    final = Image.blend(stitched, blurred, THREAD_SHEEN)
    
    return final, stroke_segments


def simulate_with_threads(flat_img: Image.Image, contours, choose_stitch_type, rng):
    """
    Original thread-based simulation (preserved for backward compatibility)
    """
    w, h = flat_img.size
    stitched = flat_img.copy()
    draw = ImageDraw.Draw(stitched, "RGBA")
    stroke_segments = []

    for cnt in contours:
        stype = choose_stitch_type(cnt)
        _, rgb = WILCOM_STITCH_COLORS.get(stype, ("unknown", (120, 120, 120)))
        x, y, bbw, bbh = cv2.boundingRect(cnt.astype(np.int32))
        if bbw <= 0 or bbh <= 0:
            continue

        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(mask, [cnt.astype(np.int32)], 255)

        pts = cnt.reshape(-1, 2).astype(np.float32)
        try:
            mean = np.mean(pts, axis=0)
            cov = np.cov((pts - mean).T)
            eigvals, eigvecs = np.linalg.eig(cov)
            main_vec = eigvecs[:, np.argmax(eigvals)]
            angle_deg = math.degrees(math.atan2(main_vec[1], main_vec[0]))
        except Exception:
            angle_deg = 45.0

        ang = math.radians(angle_deg)
        dirx, diry = math.cos(ang), math.sin(ang)
        perpx, perpy = -diry, dirx

        spacing = max(2, int(THREAD_SPACING_PX / max(0.2, THREAD_DENSITY)))
        diag = int(math.hypot(bbw, bbh)) + 4

        for t in range(-diag, diag, spacing):
            cx = int(x + bbw / 2 + t * perpx)
            cy = int(y + bbh / 2 + t * perpy)
            for s in range(-diag, diag, max(2, spacing // 2)):
                sx = int(cx + s * dirx + rng.uniform(-THREAD_JITTER, THREAD_JITTER))
                sy = int(cy + s * diry + rng.uniform(-THREAD_JITTER, THREAD_JITTER))
                if sx < 0 or sy < 0 or sx >= w or sy >= h:
                    continue
                if mask[sy, sx] == 0:
                    continue
                seg_len = int(THREAD_LENGTH_PX * (0.7 + 0.6 * rng.random()))
                ex = int(sx + seg_len * dirx + rng.uniform(-THREAD_JITTER, THREAD_JITTER))
                ey = int(sy + seg_len * diry + rng.uniform(-THREAD_JITTER, THREAD_JITTER))

                # ensure endpoint inside area (shorten if necessary)
                if not (0 <= ex < w and 0 <= ey < h and mask[ey, ex] != 0):
                    found = False
                    for r in range(3):
                        frac = 1.0 - (r + 1) / 4.0
                        ex_try = int(sx + seg_len * frac * dirx)
                        ey_try = int(sy + seg_len * frac * diry)
                        if 0 <= ex_try < w and 0 <= ey_try < h and mask[ey_try, ex_try] != 0:
                            ex, ey = ex_try, ey_try
                            found = True
                            break
                    if not found:
                        continue

                shade_factor = 0.80 + 0.35 * rng.random()
                stroke_col = (
                    min(255, int(rgb[0] * shade_factor)),
                    min(255, int(rgb[1] * shade_factor)),
                    min(255, int(rgb[2] * shade_factor)),
                    200
                )
                draw.line([(sx, sy), (ex, ey)], fill=stroke_col, width=1)
                stroke_segments.append(((sx, sy), (ex, ey), stype))

    # mild motion-like smoothing to simulate sheen (deterministic)
    def motion_blur(img_pil: Image.Image, angle_deg: float, size: int = 9) -> Image.Image:
        arr = np.array(img_pil.convert("RGBA")).astype(np.uint8)
        k = np.zeros((size, size), dtype=np.float32)
        c = size // 2
        for i in range(size):
            k[c, i] = 1.0
        M = cv2.getRotationMatrix2D((c, c), angle_deg, 1.0)
        k = cv2.warpAffine(k, M, (size, size))
        if k.sum() == 0:
            k[c, :] = 1.0
        k = k / (k.sum() + 1e-9)
        out = np.zeros_like(arr)
        for ch in range(3):
            out[:, :, ch] = cv2.filter2D(arr[:, :, ch], -1, k)
        out[:, :, 3] = arr[:, :, 3]
        return Image.fromarray(out)

    blurred = motion_blur(stitched, angle_deg=45.0, size=9)
    final = Image.blend(stitched, blurred, THREAD_SHEEN)
    return final, stroke_segments
