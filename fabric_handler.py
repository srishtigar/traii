# fabric_handler.py
"""
Fabric handler module for embroidery design background selection.
Allows users to select a fabric type and optionally tint it with a solid color.
"""

import os
from PIL import Image, ImageChops
import numpy as np

def make_white_transparent(img, threshold=240):
    """
    Converts white or near-white pixels in an RGBA image to transparent.
    This is a common fix when the input image has a white background instead of a transparent one.
    """
    img = img.convert("RGBA")
    data = np.array(img)
    
    # Check for white or near-white pixels (all R, G, B channels > threshold)
    # The image array shape is (height, width, channels)
    
    # Create a boolean mask for white areas across the first three channels (RGB)
    # We use np.all to check if all three color channels are above the threshold
    white_areas = np.all(data[:, :, :3] > threshold, axis=2)
    
    # Set the alpha channel (the 4th channel, index 3) to 0 for the white areas
    data[white_areas, 3] = 0
    
    return Image.fromarray(data, 'RGBA')

# Increase PIL's image size limit to handle large fabric images
Image.MAX_IMAGE_PIXELS = None  # Remove the limit entirely (or set to a larger value like 500000000)

# Define available fabric types and their image paths (RELATIVE to this file)
FABRIC_TYPES = {
    "chiffon_sunlight": "fabrics/chiffon_sunlight.jpg",
    "velvet": "fabrics/velvet.jpg",
    "chiffon": "fabrics/chiffon.jpg"
}

def get_available_fabrics():
    """
    Returns a list of available fabric type names.
    """
    return list(FABRIC_TYPES.keys())

def get_fabric_path(fabric_name):
    """
    Returns the file path for a given fabric name.
    Returns None if fabric name is not found.
    """
    if fabric_name not in FABRIC_TYPES:
        return None
    
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    fabric_path = os.path.join(script_dir, FABRIC_TYPES[fabric_name])
    
    if not os.path.exists(fabric_path):
        return None
    
    return fabric_path

def load_solid_color_texture(hex_color, target_width, target_height):
    """
    Creates a solid color image of the target dimensions from a hex color code.
    
    Args:
        hex_color: The color code (e.g., "#FF0000" for red).
        target_width: Desired width in pixels.
        target_height: Desired height in pixels.
        
    Returns:
        PIL Image object with the solid color.
    """
    try:
        return Image.new("RGBA", (target_width, target_height), hex_color)
    except ValueError:
        print(f"Warning: Invalid hex color code '{hex_color}'. Using default white.")
        return Image.new("RGBA", (target_width, target_height), "#FFFFFF")

def tint_fabric(fabric_img, hex_color):
    """
    Tints a fabric image with a solid color.
    
    Args:
        fabric_img: PIL Image object of the fabric texture.
        hex_color: The color code (e.g., "#FF0000").
        
    Returns:
        PIL Image object of the tinted fabric.
    """
    try:
        # 1. Convert fabric to L (Luminosity/Grayscale) to get the texture detail
        fabric_l = fabric_img.convert("L")
        
        # 2. Create a solid color image of the same size
        color_img = Image.new("RGB", fabric_img.size, hex_color)
        
        # 3. Create a white base image
        white_base = Image.new("RGB", fabric_img.size, "#FFFFFF")
        
        # 4. Use the grayscale image as a mask to blend the color_img onto the white_base.
        # This is a common technique to apply a color while preserving the texture's luminosity.
        # The darker parts of the grayscale image will show more of the color_img,
        # and the lighter parts will show more of the white_base.
        # To invert this (so darker parts of the texture are darker color), we need to invert the mask.
        
        # Invert the luminosity mask (255 - L)
        inverted_l = ImageChops.invert(fabric_l)
        
        # Composite the color image over the white base using the inverted luminosity as the mask.
        # This is equivalent to a "Color" blend mode over a white base, which preserves texture.
        tinted_fabric = Image.composite(color_img, white_base, inverted_l.convert("L"))
        
        # Restore the alpha channel if the original fabric had one
        if fabric_img.mode == "RGBA":
            tinted_fabric.putalpha(fabric_img.getchannel('A'))
            return tinted_fabric.convert("RGBA")
        
        return tinted_fabric.convert("RGBA")
        
    except Exception as e:
        print(f"Error tinting fabric: {e}")
        return fabric_img.convert("RGBA") # Return original fabric as fallback

def load_fabric_texture(fabric_name, target_width, target_height, hex_color=None):
    """
    Loads and prepares a fabric texture image.
    Tiles or crops the fabric to match the target dimensions, and optionally tints it.
    
    Args:
        fabric_name: Name of the fabric (e.g., "chiffon_sunlight", "velvet", "chiffon")
        target_width: Desired width in pixels
        target_height: Desired height in pixels
        hex_color: Optional hex color code to tint the fabric.
    
    Returns:
        PIL Image object with the fabric texture, or None if fabric not found
    """
    fabric_path = get_fabric_path(fabric_name)
    
    if fabric_path is None:
        return None
    
    try:
        # Load the fabric image
        fabric_img = Image.open(fabric_path).convert("RGBA")
        
        # Apply tinting if a color is provided
        if hex_color:
            fabric_img = tint_fabric(fabric_img, hex_color)
            
        fabric_w, fabric_h = fabric_img.size
        
        # Calculate how many times we need to tile the fabric
        tiles_x = (target_width // fabric_w) + 2
        tiles_y = (target_height // fabric_h) + 2
        
        # Create a larger tiled image
        tiled_width = tiles_x * fabric_w
        tiled_height = tiles_y * fabric_h
        tiled_fabric = Image.new("RGBA", (tiled_width, tiled_height))
        
        # Tile the fabric
        for i in range(tiles_x):
            for j in range(tiles_y):
                tiled_fabric.paste(fabric_img, (i * fabric_w, j * fabric_h))
        
        # Crop to exact target size
        cropped_fabric = tiled_fabric.crop((0, 0, target_width, target_height))
        
        return cropped_fabric
    
    except Exception as e:
        print(f"Error loading fabric texture: {e}")
        return None

def composite_embroidery_on_fabric(embroidery_img, fabric_name, hex_color=None):
    """
    Composites an embroidery design image onto a fabric background, optionally tinted.
    
    Args:
        embroidery_img: PIL Image object of the embroidery design (should have RGBA mode)
        fabric_name: Name of the fabric (e.g., "chiffon") or "solid" for a plain color.
        hex_color: Optional hex color code (e.g., "#FF0000"). Required if fabric_name is "solid".
    
    Returns:
        PIL Image object with embroidery composited on background, or original image if background not found
    """
    if fabric_name is None or fabric_name == "" or fabric_name == "none":
        return embroidery_img
    
    # Ensure embroidery image is in RGBA mode
    if embroidery_img.mode != "RGBA":
        embroidery_img = embroidery_img.convert("RGBA")
        
    # Convert white background to transparent
    embroidery_img = make_white_transparent(embroidery_img)
    
    width, height = embroidery_img.size
    
    background_texture = None
    
    # Case 1: Solid Color Background (no fabric texture)
    if fabric_name == "solid" and hex_color:
        background_texture = load_solid_color_texture(hex_color, width, height)
    
    # Case 2: Fabric Texture (with optional tint)
    elif fabric_name in FABRIC_TYPES:
        background_texture = load_fabric_texture(fabric_name, width, height, hex_color)
    
    # Case 3: Fallback (e.g., invalid fabric name)
    if background_texture is None:
        print(f"Warning: Background '{fabric_name}' with color '{hex_color}' not found. Using original image.")
        return embroidery_img
    
    # Image.alpha_composite composites the second image (embroidery_img) over the first (background_texture).
    result = Image.alpha_composite(background_texture, embroidery_img)
    
    return result

def add_fabric_to_stitched_image(stitched_img, fabric_name, hex_color=None):
    """
    Adds fabric or solid color background to a stitched embroidery image.
    This is a convenience wrapper for composite_embroidery_on_fabric.
    
    Args:
        stitched_img: PIL Image object of the stitched embroidery
        fabric_name: Name of the fabric or "solid" for a plain color.
        hex_color: Optional hex color code to tint the fabric or use as solid color.
    
    Returns:
        PIL Image with background
    """
    return composite_embroidery_on_fabric(stitched_img, fabric_name, hex_color)
