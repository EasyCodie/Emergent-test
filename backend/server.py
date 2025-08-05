from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, validator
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
    
    # Add validation
    @validator('first_name', 'last_name')
    def names_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('First name and last name are required')
        return v.strip()
    
    @validator('style')
    def style_must_be_valid(cls, v):
        valid_styles = ['elegant_cursive', 'modern_minimalist', 'classic_calligraphy', 'handwritten']
        if v not in valid_styles:
            raise ValueError(f'Style must be one of: {", ".join(valid_styles)}')
        return v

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

@app.post("/api/export-signature/{format}")
async def export_signature(format: str, request: SignatureRequest):
    """Export signature in different formats (png, jpeg, svg)"""
    try:
        logger.info(f"Exporting signature in {format} format")
        
        # Create signature text
        signature_text = f"{request.first_name} {request.last_name}"
        if request.custom_text:
            signature_text += f" {request.custom_text}"
        
        if format.lower() not in ['png', 'jpeg', 'svg']:
            raise HTTPException(status_code=400, detail="Unsupported format. Use png, jpeg, or svg")
        
        if format.lower() == 'svg':
            # Generate SVG signature
            svg_content = await create_signature_svg(
                text=signature_text,
                style=request.style,
                color=request.color,
                size=request.size
            )
            
            return StreamingResponse(
                io.BytesIO(svg_content.encode()),
                media_type="image/svg+xml",
                headers={"Content-Disposition": f"attachment; filename=signature_{request.first_name}_{request.last_name}.svg"}
            )
        else:
            # Generate PNG/JPEG signature
            signature_data = await create_signature_image(
                text=signature_text,
                style=request.style,
                color=request.color,
                size=request.size
            )
            
            # Convert base64 to bytes
            image_bytes = base64.b64decode(signature_data)
            
            if format.lower() == 'jpeg':
                # Convert PNG to JPEG
                img = Image.open(io.BytesIO(image_bytes))
                # Create white background for JPEG (no transparency)
                jpeg_img = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    jpeg_img.paste(img, mask=img.split()[-1])  # Use alpha channel as mask
                else:
                    jpeg_img.paste(img)
                
                buffer = io.BytesIO()
                jpeg_img.save(buffer, format='JPEG', quality=95)
                buffer.seek(0)
                image_bytes = buffer.getvalue()
                media_type = "image/jpeg"
            else:
                media_type = "image/png"
            
            return StreamingResponse(
                io.BytesIO(image_bytes),
                media_type=media_type,
                headers={"Content-Disposition": f"attachment; filename=signature_{request.first_name}_{request.last_name}.{format.lower()}"}
            )
        
    except Exception as e:
        logger.error(f"Error exporting signature: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export signature: {str(e)}")

async def create_signature_svg(text: str, style: str, color: str = "#000000", size: str = "medium"):
    """Create SVG signature"""
    try:
        # Size configurations
        size_config = {
            "small": {"width": 500, "height": 180, "font_size": 36},
            "medium": {"width": 700, "height": 220, "font_size": 52}, 
            "large": {"width": 900, "height": 280, "font_size": 68}
        }
        
        config = size_config.get(size, size_config["medium"])
        
        # Create SVG content based on style
        if style == "elegant_cursive":
            svg_content = f"""
            <svg width="{config['width']}" height="{config['height']}" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <style>
                        .signature-text {{ 
                            font-family: cursive; 
                            font-size: {config['font_size']}px; 
                            font-style: italic;
                            fill: {color};
                        }}
                    </style>
                </defs>
                <text x="{config['width']//2}" y="{config['height']//2}" text-anchor="middle" 
                      dominant-baseline="central" class="signature-text">{text}</text>
                <line x1="{config['width']//2 - 100}" y1="{config['height']//2 + 30}" 
                      x2="{config['width']//2 + 100}" y2="{config['height']//2 + 30}" 
                      stroke="{color}" stroke-width="2"/>
            </svg>
            """
        elif style == "modern_minimalist":
            svg_content = f"""
            <svg width="{config['width']}" height="{config['height']}" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <style>
                        .signature-text {{ 
                            font-family: sans-serif; 
                            font-size: {config['font_size']}px; 
                            font-weight: 300;
                            letter-spacing: 2px;
                            fill: {color};
                            text-transform: uppercase;
                        }}
                    </style>
                </defs>
                <text x="{config['width']//2}" y="{config['height']//2}" text-anchor="middle" 
                      dominant-baseline="central" class="signature-text">{text}</text>
                <line x1="{config['width']//2 - 80}" y1="{config['height']//2 - 20}" 
                      x2="{config['width']//2 + 80}" y2="{config['height']//2 - 20}" 
                      stroke="{color}" stroke-width="1"/>
                <line x1="{config['width']//2 - 80}" y1="{config['height']//2 + 25}" 
                      x2="{config['width']//2 + 80}" y2="{config['height']//2 + 25}" 
                      stroke="{color}" stroke-width="3"/>
            </svg>
            """
        elif style == "classic_calligraphy":
            svg_content = f"""
            <svg width="{config['width']}" height="{config['height']}" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <style>
                        .signature-text {{ 
                            font-family: serif; 
                            font-size: {config['font_size']}px; 
                            font-style: italic;
                            fill: {color};
                        }}
                    </style>
                </defs>
                <rect x="{config['width']//2 - 120}" y="{config['height']//2 - 40}" 
                      width="240" height="80" fill="none" stroke="{color}" stroke-width="2"/>
                <text x="{config['width']//2}" y="{config['height']//2}" text-anchor="middle" 
                      dominant-baseline="central" class="signature-text">{text}</text>
            </svg>
            """
        else:  # handwritten
            svg_content = f"""
            <svg width="{config['width']}" height="{config['height']}" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <style>
                        .signature-text {{ 
                            font-family: serif; 
                            font-size: {config['font_size']}px; 
                            font-style: italic;
                            fill: {color};
                        }}
                    </style>
                </defs>
                <text x="{config['width']//2}" y="{config['height']//2}" text-anchor="middle" 
                      dominant-baseline="central" class="signature-text">{text}</text>
                <path d="M {config['width']//2 - 100} {config['height']//2 + 28} Q {config['width']//2} {config['height']//2 + 32} {config['width']//2 + 100} {config['height']//2 + 28}" 
                      stroke="{color}" fill="none" stroke-width="1"/>
            </svg>
            """
        
        return svg_content
        
    except Exception as e:
        logger.error(f"Error creating SVG signature: {e}")
        raise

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

async def render_elegant_cursive(draw, text, config, color, img):
    """Render elegant cursive style with italic and decorative elements"""
    try:
        font_size = config["font_size"]
        
        # Try to load a better font, fallback to default
        try:
            from PIL import ImageFont
            # Use default font but make it larger for elegance
            font = ImageFont.load_default()
        except:
            font = None
        
        # Calculate text position (centered)
        if font:
            bbox = draw.textbbox((0, 0), text, font=font)
        else:
            bbox = draw.textbbox((0, 0), text)
            
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        # Add subtle shadow for depth
        shadow_offset = 2
        draw.text((x + shadow_offset, y + shadow_offset), text, fill=(200, 200, 200, 128), font=font)
        
        # Draw main text with elegant styling
        draw.text((x, y), text, fill=color, font=font)
        
        # Add decorative underline
        line_y = y + text_height + 10
        line_start_x = x - 20
        line_end_x = x + text_width + 20
        draw.line([(line_start_x, line_y), (line_end_x, line_y)], fill=color, width=2)
        
        # Add small flourishes
        draw.ellipse([line_start_x-5, line_y-3, line_start_x+5, line_y+3], outline=color, width=2)
        draw.ellipse([line_end_x-5, line_y-3, line_end_x+5, line_y+3], outline=color, width=2)
        
    except Exception as e:
        logger.error(f"Error rendering elegant cursive: {e}")
        # Fallback to simple text
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        draw.text((x, y), text, fill=color)

async def render_modern_minimalist(draw, text, config, color, img):
    """Render modern minimalist style with clean lines"""
    try:
        font_size = config["font_size"]
        
        try:
            from PIL import ImageFont
            font = ImageFont.load_default()
        except:
            font = None
        
        # Calculate text position (centered)
        if font:
            bbox = draw.textbbox((0, 0), text, font=font)
        else:
            bbox = draw.textbbox((0, 0), text)
            
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        # Modern minimalist approach - clean text with geometric elements
        draw.text((x, y), text, fill=color, font=font)
        
        # Add geometric elements
        # Top line
        line_y_top = y - 15
        draw.line([(x, line_y_top), (x + text_width, line_y_top)], fill=color, width=1)
        
        # Bottom line
        line_y_bottom = y + text_height + 10
        draw.line([(x, line_y_bottom), (x + text_width, line_y_bottom)], fill=color, width=3)
        
        # Corner squares
        square_size = 4
        draw.rectangle([x-10, line_y_top-2, x-10+square_size, line_y_top-2+square_size], fill=color)
        draw.rectangle([x+text_width+6, line_y_bottom-2, x+text_width+6+square_size, line_y_bottom-2+square_size], fill=color)
        
    except Exception as e:
        logger.error(f"Error rendering modern minimalist: {e}")
        # Fallback
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        draw.text((x, y), text, fill=color)

async def render_classic_calligraphy(draw, text, config, color, img):
    """Render classic calligraphy style with ornate decorations"""
    try:
        font_size = config["font_size"]
        
        try:
            from PIL import ImageFont
            font = ImageFont.load_default()
        except:
            font = None
        
        # Calculate text position (centered)
        if font:
            bbox = draw.textbbox((0, 0), text, font=font)
        else:
            bbox = draw.textbbox((0, 0), text)
            
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        
        # Add ornate background elements
        # Decorative border
        border_margin = 20
        draw.rectangle([x-border_margin, y-border_margin, x+text_width+border_margin, y+text_height+border_margin], 
                      outline=color, width=2)
        
        # Inner decorative lines
        draw.line([(x-border_margin+5, y-border_margin+5), (x+text_width+border_margin-5, y-border_margin+5)], fill=color, width=1)
        draw.line([(x-border_margin+5, y+text_height+border_margin-5), (x+text_width+border_margin-5, y+text_height+border_margin-5)], fill=color, width=1)
        
        # Add ornamental corners
        corner_size = 8
        # Top-left corner
        draw.arc([x-border_margin, y-border_margin, x-border_margin+corner_size, y-border_margin+corner_size], 0, 90, fill=color, width=2)
        # Top-right corner  
        draw.arc([x+text_width+border_margin-corner_size, y-border_margin, x+text_width+border_margin, y-border_margin+corner_size], 90, 180, fill=color, width=2)
        # Bottom-left corner
        draw.arc([x-border_margin, y+text_height+border_margin-corner_size, x-border_margin+corner_size, y+text_height+border_margin], 270, 360, fill=color, width=2)
        # Bottom-right corner
        draw.arc([x+text_width+border_margin-corner_size, y+text_height+border_margin-corner_size, x+text_width+border_margin, y+text_height+border_margin], 180, 270, fill=color, width=2)
        
        # Draw main text
        draw.text((x, y), text, fill=color, font=font)
        
    except Exception as e:
        logger.error(f"Error rendering classic calligraphy: {e}")
        # Fallback
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        draw.text((x, y), text, fill=color)

async def render_handwritten(draw, text, config, color, img):
    """Render handwritten style with natural variations"""
    try:
        font_size = config["font_size"]
        
        try:
            from PIL import ImageFont
            font = ImageFont.load_default()
        except:
            font = None
        
        # Calculate text position (centered)
        if font:
            bbox = draw.textbbox((0, 0), text, font=font)
        else:
            bbox = draw.textbbox((0, 0), text)
            
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        base_x = (config["width"] - text_width) // 2
        base_y = (config["height"] - text_height) // 2
        
        # Add slight randomness to make it look more handwritten
        import random
        
        # Draw each character with slight variations (simplified approach)
        char_spacing = text_width // len(text) if text else 0
        
        for i, char in enumerate(text):
            # Small random offset for handwritten effect
            offset_x = random.randint(-2, 2)
            offset_y = random.randint(-1, 1)
            
            char_x = base_x + (i * char_spacing) + offset_x
            char_y = base_y + offset_y
            
            draw.text((char_x, char_y), char, fill=color, font=font)
        
        # Add a natural underline with slight curves
        line_points = []
        line_y = base_y + text_height + 8
        for i in range(0, text_width, 5):
            x_pos = base_x + i
            y_variation = random.randint(-2, 2)
            line_points.append((x_pos, line_y + y_variation))
        
        if len(line_points) > 1:
            for i in range(len(line_points)-1):
                draw.line([line_points[i], line_points[i+1]], fill=color, width=1)
        
    except Exception as e:
        logger.error(f"Error rendering handwritten: {e}")
        # Fallback
        bbox = draw.textbbox((0, 0), text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (config["width"] - text_width) // 2
        y = (config["height"] - text_height) // 2
        draw.text((x, y), text, fill=color)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)