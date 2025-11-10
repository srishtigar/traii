#!/usr/bin/env python3
"""
EMBROIDERY CONVERTER API v2.0 - INTEGRATED WITH FABRIC HANDLING
Merged Flask embroidery endpoints into FastAPI structure
"""

import logging
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import os
import base64
from typing import Union
import time 
import cv2
import numpy as np
from sklearn.cluster import KMeans

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Form
from fastapi.responses import FileResponse, Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
import numpy as np
import cv2
from PIL import Image
from dotenv import load_dotenv

# Existing imports from the original FastAPI project
from rmbg_api.rmbg import RemoveBgAPI
from rmbg_huggingface.client import build_chain
from rmbg_huggingface.bgremover import EmbroideryBackgroundRemover
from rmbg_huggingface.bmptoimg import convert_to_png_if_needed
from config import Config
from session_manager import SessionManager
from stitch_config.pipeline import run_pipeline
from stitch_config.stitch_patterns import apply_stitch_pattern
from image_preprocessing.color_utils import classify_color_detailed
from image_preprocessing.color_extraction import (
    extract_colors_professional,
    ColorExtractor,
    quantize_to_exact_palette
)
from image_preprocessing.color_modifier import (
    apply_user_color_modifications,
    replace_colors_in_image
)
from image_preprocessing.color_utils import (
    rgb_to_hex, bgr_to_rgb, hex_to_rgb, rgb_to_bgr, 
    get_color_name, classify_color_smart, classify_color_simple
)
from svg_converter import SVGGenerator

# ===== NEW IMPORTS FOR FABRIC HANDLING =====
# Lines 66-68: Added imports for fabric handling functionality
from fabric_handler import (
    get_available_fabrics, 
    add_fabric_to_stitched_image,
    composite_embroidery_on_fabric
)

# Initialize FastAPI app
app = FastAPI(title="Embroidery Converter API v2.0 - Integrated")

# Initialize Session Manager
session_manager = SessionManager()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Remove.bg API
try:
    rmbg_client = RemoveBgAPI()
    logger.info("✓ Remove.bg API configured successfully")
except ValueError as e:
    rmbg_client = None
    logger.warning(f"⚠ Remove.bg API not configured: {e}")
    logger.warning("Will use local background remover as fallback")
except Exception as e:
    rmbg_client = None
    logger.error(f"✗ Failed to initialize Remove.bg API: {e}")

def convert_to_json_serializable(obj):
    """
    Recursively convert numpy types to native Python types for JSON serialization.
    """
    if isinstance(obj, dict):
        return {k: convert_to_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_json_serializable(item) for item in obj]
    elif isinstance(obj, np.ndarray):
        return convert_to_json_serializable(obj.tolist())
    elif isinstance(obj, (np.int64, np.int32, np.int16, np.int8)):
        return int(obj)
    elif isinstance(obj, (np.float64, np.float32, np.float16)):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    else:
        return obj

logger.info("="*60)
logger.info("EMBROIDERY CONVERTER API v2.0 - WITH FABRIC HANDLING")
logger.info("="*60)

# ===== EXISTING PYDANTIC MODELS =====
class BitmapUploadResponse(BaseModel):
    success: bool
    session_id: str
    file_type: str = "bitmap"
    width: int
    height: int
    format: str
    colors: Optional[Dict] = None
    svg_path: Optional[str] = None
    preview_url: Optional[str] = None
    removed_background_url: Optional[str] = None
    error: Optional[str] = None

class MobileImageUploadResponse(BaseModel):
    success: bool
    session_id: str
    file_type: str = "mobile"
    original_size: Dict[str, int]
    optimized_size: Dict[str, int]
    colors: Optional[Dict] = None
    svg_path: Optional[str] = None
    preview_url: Optional[str] = None
    removed_background_url: Optional[str] = None
    error: Optional[str] = None

class SketchUploadResponse(BaseModel):
    success: bool
    session_id: str
    file_type: str = "sketch"
    colors: Optional[Dict] = None
    svg_path: Optional[str] = None
    preview_url: Optional[str] = None
    removed_background_url: Optional[str] = None
    error: Optional[str] = None

class ExtractedColorsResponse(BaseModel):
    success: bool
    session_id: str
    colors: Dict
    error: Optional[str] = None

class ColorModificationRequest(BaseModel):
    session_id: str
    color_mappings: Dict[Union[str, int], str]
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc123",
                "color_mappings": {
                    "0": "#0055ff",
                    "#ff0000": "#00ff00"
                }
            }
        }

class ColorModificationResponse(BaseModel):
    success: bool
    session_id: str
    modified_colors: Optional[Dict] = None
    preview_modified_url: Optional[str] = None
    timestamp: Optional[int] = None 

class StitchTypeInfo(BaseModel):
    name: str
    color_name: str
    rgb: List[int]

class StitchTypesResponse(BaseModel):
    stitch_types: List[StitchTypeInfo]

class StitchCountItem(BaseModel):
    stitch_type: str
    color_name: str
    stitch_count: int

class StitchCountResponse(BaseModel):
    timestamp: str
    stitches: List[StitchCountItem]
    total_estimated_stitches: int

# ===== NEW PYDANTIC MODELS FOR FABRIC HANDLING =====
# Lines 219-244: Added new models for fabric-related endpoints
class FabricListResponse(BaseModel):
    """Response model for available fabrics"""
    success: bool
    fabrics: List[str]
    total_count: int

class EmbroideryProcessRequest(BaseModel):
    """Request model for embroidery processing with fabric"""
    session_id: str
    fabric_type: Optional[str] = None  # e.g., "chiffon_sunlight", "velvet", "chiffon", "solid", "none"
    hex_color: Optional[str] = None  # Optional color for tinting or solid background
    allowed_stitches: Optional[List[str]] = None  # List of allowed stitch types

class EmbroideryProcessResponse(BaseModel):
    """Response model for embroidery processing"""
    success: bool
    session_id: str # Added for session tracking
    timestamp: str
    stitches: List[StitchCountItem]
    total_estimated_stitches: int
    fabric_used: str
    flat_with_legend_url: Optional[str] = None
    stitched_with_legend_url: Optional[str] = None
    error: Optional[str] = None

# ===== EXISTING ENDPOINTS =====
# (Keep all your existing endpoints here - /upload/bitmap, /upload/mobile, /upload/sketch, etc.)
# For brevity, I'm showing the structure. You'll paste your existing endpoints here.

@app.get("/")
async def root():
    return {
        "message": "Embroidery Converter API v2.0 - Integrated with Fabric Handling",
        "version": "2.0",
        "endpoints": {
            "existing": [
                "/upload/bitmap",
                "/upload/mobile",
                "/upload/sketch",
                "/extract-colors",
                "/modify-colors",
                "/stitch-types",
                "/stitch-count"
            ],
            "new_fabric_endpoints": [
                "/fabrics/list",
                "/embroidery/process-with-fabric"
            ]
        }
    }

# ===== NEW FABRIC-RELATED ENDPOINTS =====

@app.get("/fabrics/list", response_model=FabricListResponse)
async def list_available_fabrics():
    """
    Get list of available fabric types for embroidery backgrounds.
    
    Lines 277-294: New endpoint to list available fabrics
    """
    try:
        fabrics = get_available_fabrics()
        logger.info(f"✓ Retrieved {len(fabrics)} available fabrics")
        
        return FabricListResponse(
            success=True,
            fabrics=fabrics,
            total_count=len(fabrics)
        )
    except Exception as e:
        logger.error(f"Failed to retrieve fabrics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/embroidery/process-with-fabric", response_model=EmbroideryProcessResponse)
async def process_embroidery_with_fabric(
    session_id: str = Form(...), # Added session_id as a required form parameter
    image: UploadFile = File(...),
    fabric_type: Optional[str] = Form(None),
    hex_color: Optional[str] = Form(None),
    allowed_stitches: Optional[str] = Form(None)  # JSON string of list
):
    """
    Process embroidery image with optional fabric background and color tinting.
    
    Lines 297-403: New endpoint for embroidery processing with fabric backgrounds
    
    Args:
        session_id: The unique session ID for the current user's process.
        image: The embroidery image file to process
        fabric_type: Fabric type ("chiffon_sunlight", "velvet", "chiffon", "solid", "none")
        hex_color: Optional hex color code for tinting fabric or solid background (e.g., "#FF0000")
        allowed_stitches: JSON string of allowed stitch types (e.g., '["Run Stitch", "Satin Fill"]')
    
    Returns:
        Processed embroidery with stitch counts and preview images
    """
    temp_path = None
    
    # 1. Validate Session ID
    if not session_manager.is_valid_session(session_id):
        logger.error(f"Invalid session ID provided: {session_id}")
        raise HTTPException(status_code=400, detail="Invalid or expired session ID.")

    # 2. Retrieve session data (optional, but good practice)
    session_data = session_manager.get_session_data(session_id)
    logger.info(f"Processing request for session: {session_id}. Data: {session_data}")
    
    try:
        # Validate file type
        if not image.content_type or not image.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image.")
        
        # Create temporary directory
        upload_dir = Path("uploads/embroidery")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded file
        # Use session_id for file naming to link output to session
        timestamp = int(time.time() * 1000)
        filename = f"embroidery_{session_id}_{timestamp}_{image.filename}"
        temp_path = upload_dir / filename
        
        with open(temp_path, "wb") as f:
            content = await image.read()
            f.write(content)
        
        logger.info(f"✓ Saved uploaded image: {temp_path}")
        
        # Parse allowed_stitches if provided
        parsed_allowed_stitches = None
        if allowed_stitches:
            try:
                parsed_allowed_stitches = json.loads(allowed_stitches)
                logger.info(f"✓ Allowed stitches: {parsed_allowed_stitches}")
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON for allowed_stitches: {allowed_stitches}")
        
        # Normalize fabric_type
        if fabric_type and fabric_type.lower() in ["none", "", "null"]:
            fabric_type = None
        
        # Normalize hex_color
        if hex_color and hex_color.lower() in ["none", "", "null"]:
            hex_color = None
        
        logger.info(f"Processing with fabric_type={fabric_type}, hex_color={hex_color}")
        
        # Run the embroidery pipeline with fabric support
        result = run_pipeline(
            input_path=str(temp_path),
            allowed_stitches=parsed_allowed_stitches,
            fabric_type=fabric_type,
            hex_color=hex_color
        )
        
        logger.info(f"✓ Pipeline completed: {result['total_estimated_stitches']} stitches")
        
        # Save result images to files for serving
        output_dir = Path("outputs/embroidery")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Use session_id in output filenames
        flat_filename = f"flat_{session_id}_{timestamp}.png"
        stitched_filename = f"stitched_{session_id}_{timestamp}.png"
        
        flat_path = output_dir / flat_filename
        stitched_path = output_dir / stitched_filename
        
        # Decode base64 images and save
        if "flat_with_legend" in result["images"]:
            flat_data = result["images"]["flat_with_legend"].split(",")[1]
            with open(flat_path, "wb") as f:
                f.write(base64.b64decode(flat_data))
        
        if "stitched_with_legend" in result["images"]:
            stitched_data = result["images"]["stitched_with_legend"].split(",")[1]
            with open(stitched_path, "wb") as f:
                f.write(base64.b64decode(stitched_data))
        
        # Convert stitches to response format
        stitch_items = [
            StitchCountItem(
                stitch_type=s["stitch_type"],
                color_name=s["color_name"],
                stitch_count=s["stitch_count"]
            )
            for s in result["stitches"]
        ]
        
        return EmbroideryProcessResponse(
            success=True,
            session_id=session_id, # Return the session_id
            timestamp=result["timestamp"],
            stitches=stitch_items,
            total_estimated_stitches=result["total_estimated_stitches"],
            fabric_used=result["fabric_used"],
            flat_with_legend_url=f"/outputs/embroidery/{flat_filename}",
            stitched_with_legend_url=f"/outputs/embroidery/{stitched_filename}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Embroidery processing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Optional: Clean up temporary file
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
                logger.info(f"✓ Cleaned up temporary file: {temp_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up {temp_path}: {e}")


# Mount static directories for serving images
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ===== YOUR EXISTING ENDPOINTS GO HERE =====
# Paste all your existing endpoints from the original FastAPI project:
# - /upload/bitmap
# - /upload/mobile
# - /upload/sketch
# - /extract-colors
# - /modify-colors
# - /stitch-types
# - /stitch-count
# etc.

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting Embroidery Converter API v2.0 with Fabric Handling...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
