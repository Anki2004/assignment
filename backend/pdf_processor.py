import fitz  # PyMuPDF
import base64
from typing import Tuple


def extract_from_pdf(pdf_bytes: bytes, source_label: str) -> Tuple[str, list]:
    """
    Extract text and images from a PDF.
    Returns (full_text, images_list)
    
    Each image dict: {id, page, index, ext, data (base64), source}
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    full_text = ""
    images = []
    seen_xrefs = set()

    for page_num, page in enumerate(doc):
        page_label = page_num + 1
        full_text += f"\n=== {source_label} | Page {page_label} ===\n"
        full_text += page.get_text()

        for img_idx, img_info in enumerate(page.get_images(full=True)):
            xref = img_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)

            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image.get("ext", "png")

                # Skip very small images (icons/artifacts, < 5KB)
                if len(image_bytes) < 5000:
                    continue

                img_b64 = base64.b64encode(image_bytes).decode()
                img_id = f"{source_label}_p{page_label}_i{img_idx}"

                images.append({
                    "id": img_id,
                    "page": page_label,
                    "index": img_idx,
                    "ext": image_ext,
                    "data": img_b64,
                    "source": source_label,
                })
            except Exception:
                continue

    doc.close()
    return full_text, images


def build_image_manifest(images: list) -> str:
    """Build a text manifest listing all image IDs for the Claude prompt."""
    lines = []
    for img in images:
        lines.append(
            f"  - ID: {img['id']} | Source: {img['source']} | Page: {img['page']}"
        )
    return "\n".join(lines)