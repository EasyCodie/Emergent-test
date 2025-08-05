from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import os
from motor.motor_asyncio import AsyncIOMotorClient
import io
import base64
from PIL import Image, ImageDraw, ImageFont
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Signature Generator API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
client = AsyncIOMotorClient(MONGO_URL)
db = client.signature_generator

# Pydantic models
class SignatureRequest(BaseModel):
    first_name: str
    last_name: str
    custom_text: Optional[str] = ""
    style: str
    color: Optional[str] = "#000000"
    size: Optional[str] = "medium"

class SignatureStyle(BaseModel):
    id: str
    name: str
    description: str
    preview_url: Optional[str] = None

# Signature styles configuration
SIGNATURE_STYLES = [
    {
        "id": "elegant_cursive",
        "name": "Elegant Cursive",
        "description": "Flowing, sophisticated script with graceful curves"
    },
    {
        "id": "modern_minimalist", 
        "name": "Modern Minimalist",
        "description": "Clean, geometric lines with contemporary appeal"
    },
    {
        "id": "classic_calligraphy",
        "name": "Classic Calligraphy", 
        "description": "Traditional ornate style with artistic flourishes"
    },
    {
        "id": "handwritten",
        "name": "Natural Handwritten",
        "description": "Casual, authentic handwriting style"
    }
]

@app.get("/")
async def root():
    return {"message": "Signature Generator API is running"}

@app.get("/api/health")
async def health_check():
    try:
        # Test database connection
        await db.list_collection_names()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Service unhealthy")

@app.get("/api/signature-styles")
async def get_signature_styles():
    """Get all available signature styles"""
    return {"styles": SIGNATURE_STYLES}

@app.post("/api/generate-signature")
async def generate_signature(request: SignatureRequest):
    """Generate signature based on user preferences"""
    try:
        logger.info(f"Generating signature for {request.first_name} {request.last_name}")
        
        # Create signature text
        signature_text = f"{request.first_name} {request.last_name}"
        if request.custom_text:
            signature_text += f" {request.custom_text}"
        
        # Generate signature image
        signature_data = await create_signature_image(
            text=signature_text,
            style=request.style,
            color=request.color,
            size=request.size
        )
        
        # Save signature to database (optional)
        signature_doc = {
            "first_name": request.first_name,
            "last_name": request.last_name,
            "custom_text": request.custom_text,
            "style": request.style,
            "color": request.color,
            "size": request.size,
            "signature_data": signature_data
        }
        
        result = await db.signatures.insert_one(signature_doc)
        
        return {
            "success": True,
            "signature_id": str(result.inserted_id),
            "signature_data": signature_data,
            "preview_url": f"data:image/png;base64,{signature_data}"
        }
        
    except Exception as e:
        logger.error(f"Error generating signature: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate signature: {str(e)}")

async def create_signature_image(text: str, style: str, color: str = "#000000", size: str = "medium"):
    """Create signature image using PIL"""
    try:
        # Size configurations
        size_config = {
            "small": {"width": 500, "height": 180, "font_size": 36},
            "medium": {"width": 700, "height": 220, "font_size": 52}, 
            "large": {"width": 900, "height": 280, "font_size": 68}
        }
        
        config = size_config.get(size, size_config["medium"])
        
        # Create image with white background
        img = Image.new('RGBA', (config["width"], config["height"]), (255, 255, 255, 255))
        draw = ImageDraw.Draw(img)
        
        # Apply style-specific rendering
        if style == "elegant_cursive":
            await render_elegant_cursive(draw, text, config, color, img)
        elif style == "modern_minimalist":
            await render_modern_minimalist(draw, text, config, color, img)
        elif style == "classic_calligraphy":
            await render_classic_calligraphy(draw, text, config, color, img)
        else:  # handwritten
            await render_handwritten(draw, text, config, color, img)
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        signature_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return signature_base64
        
    except Exception as e:
        logger.error(f"Error creating signature image: {e}")
        raise

async def render_elegant_cursive(draw, text, config, color):
    """Render elegant cursive style"""
    try:
        # Use default font for now - can be enhanced with custom fonts
        font_size = config["font_size"]
        # For cursive effect, we'll use italic and add some styling
        
        # Calculate text position (centered)
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        # Draw text with elegant cursive styling
        draw.text((x, y), text, fill=color)
        
    except Exception as e:
        logger.error(f"Error rendering elegant cursive: {e}")
        raise

async def render_modern_minimalist(draw, text, config, color):
    """Render modern minimalist style"""
    try:
        font_size = config["font_size"]
        
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        draw.text((x, y), text, fill=color)
        
    except Exception as e:
        logger.error(f"Error rendering modern minimalist: {e}")
        raise

async def render_classic_calligraphy(draw, text, config, color):
    """Render classic calligraphy style"""
    try:
        font_size = config["font_size"]
        
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        # Add decorative elements for calligraphy
        draw.text((x, y), text, fill=color)
        
    except Exception as e:
        logger.error(f"Error rendering classic calligraphy: {e}")
        raise

async def render_handwritten(draw, text, config, color):
    """Render handwritten style"""
    try:
        font_size = config["font_size"]
        
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        draw.text((x, y), text, fill=color)
        
    except Exception as e:
        logger.error(f"Error rendering handwritten: {e}")
        raise

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)