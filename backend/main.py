"""
DDR Report Generation API
FastAPI backend — accepts 2 PDFs, returns structured DDR JSON + images
"""

import os
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from backend.pdf_processor import extract_from_pdf, build_image_manifest
from backend.report_generator import generate_ddr
load_dotenv()
app = FastAPI(
    title="DDR Report Generator",
    description="Converts inspection + thermal PDF data into a structured Detailed Diagnostic Report",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "DDR Generator"}


@app.post("/generate-ddr")
async def generate_ddr_report(
    inspection_pdf: UploadFile = File(..., description="Site inspection report PDF"),
    thermal_pdf: UploadFile = File(..., description="Thermal imaging report PDF"),
    api_key: str = Form(default="", description="Anthropic API key (optional if set in env)"),
):
    """
    Main endpoint. Upload both PDFs → get back structured DDR + images.

    Response:
    {
        "ddr": { ...structured report... },
        "images": { "image_id": { "data": "base64...", "ext": "jpg" }, ... }
    }
    """
    # Validate file types
    for f in [inspection_pdf, thermal_pdf]:
        if not f.filename.lower().endswith(".pdf"):
            raise HTTPException(400, detail=f"File '{f.filename}' is not a PDF")

    inspection_bytes = await inspection_pdf.read()
    thermal_bytes = await thermal_pdf.read()

    if len(inspection_bytes) == 0 or len(thermal_bytes) == 0:
        raise HTTPException(400, detail="One or both uploaded files are empty")

    # --- Extract text + images from both PDFs ---
    try:
        inspection_text, inspection_images = extract_from_pdf(inspection_bytes, "INSPECTION")
        thermal_text, thermal_images = extract_from_pdf(thermal_bytes, "THERMAL")
    except Exception as e:
        raise HTTPException(500, detail=f"PDF extraction failed: {str(e)}")

    all_images = inspection_images + thermal_images
    image_manifest = build_image_manifest(all_images)

    # --- Build image lookup dict (id → data) ---
    image_store = {
        img["id"]: {"data": img["data"], "ext": img["ext"], "page": img["page"], "source": img["source"]}
        for img in all_images
    }

    # --- Call OpenAI to generate DDR ---
    effective_key = api_key.strip() or os.getenv("OPENAI_API_KEY", "")
    if not effective_key:
        raise HTTPException(400, detail="OpenAI API key required. Pass via form field or set OPENAI_API_KEY env var.")

    try:
        ddr = generate_ddr(inspection_text, thermal_text, image_manifest, api_key=effective_key)
    except Exception as e:
        raise HTTPException(500, detail=f"Report generation failed: {str(e)}")

    # --- Filter image_store to only images referenced in the DDR ---
    referenced_ids = set()
    for area in ddr.get("area_observations", []):
        for img_id in area.get("image_ids", []):
            referenced_ids.add(img_id)

    # Include only referenced images in response (keep payload manageable)
    # If no references found, include a sample of images from each source
    if not referenced_ids:
        sample_inspection = [img["id"] for img in inspection_images[:6]]
        sample_thermal = [img["id"] for img in thermal_images[:6]]
        referenced_ids = set(sample_inspection + sample_thermal)

    filtered_images = {k: v for k, v in image_store.items() if k in referenced_ids}

    return JSONResponse(
        content={
            "ddr": ddr,
            "images": filtered_images,
            "meta": {
                "inspection_pages": inspection_text.count("=== INSPECTION"),
                "thermal_pages": thermal_text.count("=== THERMAL"),
                "total_images_extracted": len(all_images),
                "images_referenced_in_report": len(filtered_images),
            },
        }
    )