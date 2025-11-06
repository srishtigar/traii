# stitch_patterns.py
"""
Defines visual patterns/textures for Wilcom stitch types.
Each pattern function generates a visual representation that can be applied to stitch visualization.
"""

import numpy as np
from PIL import Image, ImageDraw


def draw_run_stitch(draw, points, color, width=2):
    """
    Run Stitch: Simple continuous line connecting points.
    """
    if len(points) < 2:
        return
    for i in range(len(points) - 1):
        draw.line([points[i], points[i + 1]], fill=color, width=width)


def draw_triple_run(draw, points, color, width=2):
    """
    Triple Run: Three parallel lines following the path.
    """
    if len(points) < 2:
        return
    offset = width
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        # Main line
        draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
        # Parallel lines (offset)
        dx = y2 - y1
        dy = x1 - x2
        length = np.sqrt(dx**2 + dy**2)
        if length > 0:
            dx, dy = dx / length * offset, dy / length * offset
            draw.line([(x1 + dx, y1 + dy), (x2 + dx, y2 + dy)], fill=color, width=max(1, width - 1))
            draw.line([(x1 - dx, y1 - dy), (x2 - dx, y2 - dy)], fill=color, width=max(1, width - 1))


def draw_backstitch(draw, points, color, width=2):
    """
    Backstitch: Dashed line pattern with overlapping segments.
    """
    if len(points) < 2:
        return
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        # Draw dashed segments
        segments = 5
        for j in range(segments):
            if j % 2 == 0:
                sx = x1 + (x2 - x1) * j / segments
                sy = y1 + (y2 - y1) * j / segments
                ex = x1 + (x2 - x1) * (j + 1) / segments
                ey = y1 + (y2 - y1) * (j + 1) / segments
                draw.line([(sx, sy), (ex, ey)], fill=color, width=width)


def draw_stem_stitch(draw, points, color, width=2):
    """
    Stem Stitch: Diagonal cross-hatching along the path.
    """
    if len(points) < 2:
        return
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
        # Add small diagonal marks
        mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
        draw.line([(mid_x - 2, mid_y - 2), (mid_x + 2, mid_y + 2)], fill=color, width=1)


def draw_triple_stem_stitch(draw, points, color, width=2):
    """
    Triple Stem Stitch: Three parallel lines with diagonal marks.
    """
    draw_triple_run(draw, points, color, width)
    # Add diagonal marks
    for i in range(0, len(points) - 1, 2):
        x, y = points[i]
        draw.line([(x - 3, y - 3), (x + 3, y + 3)], fill=color, width=1)


def draw_satin(draw, points, color, width=4):
    """
    Input C (Satin): Dense parallel lines perpendicular to path direction.
    """
    if len(points) < 2:
        return
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        # Calculate perpendicular direction
        dx = y2 - y1
        dy = x1 - x2
        length = np.sqrt(dx**2 + dy**2)
        if length > 0:
            dx, dy = dx / length * width, dy / length * width
            # Draw multiple parallel lines
            for offset in np.linspace(-width/2, width/2, 5):
                ox, oy = dx * offset / width, dy * offset / width
                draw.line([(x1 + ox, y1 + oy), (x2 + ox, y2 + oy)], fill=color, width=2)


def draw_star_fill(draw, bbox, color):
    """
    Star Fill: Star-shaped pattern filling the area.
    """
    x1, y1, x2, y2 = bbox
    center_x, center_y = (x1 + x2) / 2, (y1 + y2) / 2
    radius = min(x2 - x1, y2 - y1) / 4
    
    # Draw star pattern
    for angle in range(0, 360, 45):
        rad = np.radians(angle)
        ex = center_x + radius * np.cos(rad)
        ey = center_y + radius * np.sin(rad)
        draw.line([(center_x, center_y), (ex, ey)], fill=color, width=2)


def draw_tatami_fill(draw, bbox, color):
    """
    Tatami Fill: Parallel diagonal lines filling the area (brick-like pattern).
    """
    x1, y1, x2, y2 = bbox
    spacing = 5
    
    # Draw diagonal lines
    for offset in range(int(x1 - y2), int(x2 - y1 + y2 - y1), spacing):
        draw.line([(x1, y1 + offset - x1), (x2, y1 + offset - x1 + (x2 - x1))], fill=color, width=1)


def draw_satin_fill(draw, bbox, color):
    """
    Satin Fill: Dense horizontal lines filling the area.
    """
    x1, y1, x2, y2 = bbox
    spacing = 2
    
    for y in range(int(y1), int(y2), spacing):
        draw.line([(x1, y), (x2, y)], fill=color, width=1)


def draw_shading_stitch(draw, bbox, color):
    """
    Shading Stitch: Gradient-like pattern with varying density.
    """
    x1, y1, x2, y2 = bbox
    steps = 10
    
    for i in range(steps):
        y = y1 + (y2 - y1) * i / steps
        spacing = 2 + i * 0.5
        for x in np.arange(x1, x2, spacing):
            draw.point((x, y), fill=color)


def draw_contour_stitch(draw, points, color, width=2):
    """
    Contour Stitch: Following the outline with wavy pattern.
    """
    if len(points) < 2:
        return
    
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        # Add wave effect
        mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
        offset = 3
        draw.line([(x1, y1), (mid_x + offset, mid_y), (x2, y2)], fill=color, width=width)


def draw_straight_fill(draw, bbox, color):
    """
    Straight Fill: Vertical straight lines filling the area.
    """
    x1, y1, x2, y2 = bbox
    spacing = 4
    
    for x in range(int(x1), int(x2), spacing):
        draw.line([(x, y1), (x, y2)], fill=color, width=1)


def draw_offset_fill(draw, bbox, color):
    """
    Offset Fill: Zigzag pattern filling the area.
    """
    x1, y1, x2, y2 = bbox
    spacing = 6
    
    for y in range(int(y1), int(y2), spacing):
        points = []
        for x in range(int(x1), int(x2), spacing):
            if len(points) % 2 == 0:
                points.append((x, y))
            else:
                points.append((x, y + spacing / 2))
        if len(points) > 1:
            draw.line(points, fill=color, width=1)


def draw_cross_stitch(draw, bbox, color):
    """
    Cross Stitch: X-shaped crosses filling the area.
    """
    x1, y1, x2, y2 = bbox
    spacing = 8
    
    for y in range(int(y1), int(y2), spacing):
        for x in range(int(x1), int(x2), spacing):
            draw.line([(x - 2, y - 2), (x + 2, y + 2)], fill=color, width=1)
            draw.line([(x - 2, y + 2), (x + 2, y - 2)], fill=color, width=1)


def draw_sandwich_stitch(draw, points, color, width=3):
    """
    Sandwich Stitch: Double lines with fill between them.
    """
    if len(points) < 2:
        return
    
    offset = width
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        
        dx = y2 - y1
        dy = x1 - x2
        length = np.sqrt(dx**2 + dy**2)
        if length > 0:
            dx, dy = dx / length * offset, dy / length * offset
            # Draw two parallel lines
            draw.line([(x1 + dx, y1 + dy), (x2 + dx, y2 + dy)], fill=color, width=2)
            draw.line([(x1 - dx, y1 - dy), (x2 - dx, y2 - dy)], fill=color, width=2)


def draw_coil_stitch(draw, points, color, width=2):
    """
    Coil Stitch: Spiral/coil pattern along the path.
    """
    if len(points) < 2:
        return
    
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        # Draw small circles along the path
        steps = 5
        for j in range(steps):
            x = x1 + (x2 - x1) * j / steps
            y = y1 + (y2 - y1) * j / steps
            draw.ellipse([(x - 2, y - 2), (x + 2, y + 2)], outline=color, width=1)


def draw_cording_branch_stitch(draw, points, color, width=2):
    """
    Cording Branch Stitch: Main line with small branches.
    """
    if len(points) < 2:
        return
    
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
        
        # Add branches
        mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
        draw.line([(mid_x, mid_y), (mid_x + 4, mid_y - 4)], fill=color, width=1)
        draw.line([(mid_x, mid_y), (mid_x - 4, mid_y + 4)], fill=color, width=1)


def draw_spiral_stitch(draw, bbox, color):
    """
    Spiral Stitch: Spiral pattern from center outward.
    """
    x1, y1, x2, y2 = bbox
    center_x, center_y = (x1 + x2) / 2, (y1 + y2) / 2
    max_radius = min(x2 - x1, y2 - y1) / 2
    
    points = []
    for angle in range(0, 720, 10):
        rad = np.radians(angle)
        radius = max_radius * angle / 720
        x = center_x + radius * np.cos(rad)
        y = center_y + radius * np.sin(rad)
        points.append((x, y))
    
    if len(points) > 1:
        draw.line(points, fill=color, width=1)


def draw_sequence_stitch(draw, points, color, width=2):
    """
    3 & 5 Sequence Stitch: Alternating pattern of 3 and 5 stitches.
    """
    if len(points) < 2:
        return
    
    sequence = [3, 5]
    seq_idx = 0
    
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        
        # Draw based on sequence
        if i % sequence[seq_idx % 2] == 0:
            draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
            seq_idx += 1


def draw_paghadi_stitch(draw, points, color, width=2):
    """
    Paghadi Stitch: Turban-like twisted pattern.
    """
    if len(points) < 2:
        return
    
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        
        # Draw twisted pattern
        mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
        draw.line([(x1, y1), (mid_x + 3, mid_y - 3), (x2, y2)], fill=color, width=width)
        draw.line([(x1, y1), (mid_x - 3, mid_y + 3), (x2, y2)], fill=color, width=1)


def draw_e_stitch(draw, points, color, width=2):
    """
    E-Stitch: E-shaped pattern along the path.
    """
    if len(points) < 2:
        return
    
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
        
        # Add E-shape marks
        if i % 2 == 0:
            draw.line([(x1, y1), (x1 + 4, y1)], fill=color, width=1)
            draw.line([(x1, y1 + 2), (x1 + 3, y1 + 2)], fill=color, width=1)
            draw.line([(x1, y1 + 4), (x1 + 4, y1 + 4)], fill=color, width=1)


# Mapping of stitch types to their drawing functions
STITCH_PATTERN_FUNCTIONS = {
    "Run Stitch": draw_run_stitch,
    "Triple Run": draw_triple_run,
    "Backstitch": draw_backstitch,
    "Stem Stitch": draw_stem_stitch,
    "Triple Stem Stitch": draw_triple_stem_stitch,
    "Input C (Satin)": draw_satin,
    "Star Fill": draw_star_fill,
    "Tatami Fill": draw_tatami_fill,
    "Satin Fill": draw_satin_fill,
    "Shading Stitch": draw_shading_stitch,
    "Contour Stitch": draw_contour_stitch,
    "Straight Fill": draw_straight_fill,
    "Offset Fill": draw_offset_fill,
    "Cross Stitch": draw_cross_stitch,
    "Sandwich Stitch": draw_sandwich_stitch,
    "Coil Stitch": draw_coil_stitch,
    "Cording Branch Stitch": draw_cording_branch_stitch,
    "Spiral Stitch": draw_spiral_stitch,
    "3 & 5 Sequence Stitch": draw_sequence_stitch,
    "Paghadi Stitch": draw_paghadi_stitch,
    "E-Stitch": draw_e_stitch,
}


def get_pattern_function(stitch_type):
    """
    Returns the pattern drawing function for a given stitch type.
    
    Args:
        stitch_type: Name of the stitch type
        
    Returns:
        Pattern drawing function or None if not found
    """
    return STITCH_PATTERN_FUNCTIONS.get(stitch_type)


def apply_stitch_pattern(image, stitch_type, points_or_bbox, color, **kwargs):
    """
    Apply a stitch pattern to an image.
    
    Args:
        image: PIL Image object
        stitch_type: Name of the stitch type
        points_or_bbox: List of points [(x1,y1), (x2,y2), ...] or bbox [x1,y1,x2,y2]
        color: RGB tuple (r, g, b)
        **kwargs: Additional parameters like width
        
    Returns:
        Modified PIL Image object
    """
    draw = ImageDraw.Draw(image)
    pattern_func = get_pattern_function(stitch_type)
    
    if pattern_func is None:
        # Fallback to simple line drawing
        if isinstance(points_or_bbox[0], (list, tuple)):
            draw.line(points_or_bbox, fill=color, width=kwargs.get('width', 2))
        return image
    
    # Determine if it's a fill pattern or line pattern
    fill_patterns = ["Star Fill", "Tatami Fill", "Satin Fill", "Shading Stitch", 
                     "Straight Fill", "Offset Fill", "Cross Stitch", "Spiral Stitch"]
    
    if stitch_type in fill_patterns:
        # Expect bbox format
        pattern_func(draw, points_or_bbox, color)
    else:
        # Expect points format
        pattern_func(draw, points_or_bbox, color, kwargs.get('width', 2))
    
    return image
