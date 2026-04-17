"""
DDR Report Generator — Streamlit Frontend
Uploads inspection + thermal PDFs → renders structured DDR report with images
"""

import streamlit as st
import requests
import base64
from io import BytesIO
from PIL import Image

# ── Config ────────────────────────────────────────────────────────────────────
BACKEND_URL = "http://localhost:8000"
SEVERITY_COLORS = {
    "Low": "#27AE60",
    "Moderate": "#F39C12",
    "High": "#E67E22",
    "Critical": "#E74C3C",
    "Not Available": "#95A5A6",
}

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="DDR Report Generator",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        padding: 2rem; border-radius: 12px; margin-bottom: 2rem;
        text-align: center; color: white;
    }
    .section-card {
        background: #f8f9fa; border-left: 4px solid #0f3460;
        padding: 1.2rem 1.5rem; border-radius: 8px; margin: 1rem 0;
    }
    .area-card {
        background: white; border: 1px solid #dee2e6;
        border-radius: 10px; padding: 1.2rem; margin: 0.8rem 0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.06);
    }
    .severity-badge {
        display: inline-block; padding: 0.35rem 1rem;
        border-radius: 20px; font-weight: 700; font-size: 1.1rem;
        color: white; margin-bottom: 0.5rem;
    }
    .thermal-box {
        background: #1a1a2e; color: #00d4aa;
        padding: 0.7rem 1rem; border-radius: 6px;
        font-family: monospace; font-size: 0.9rem; margin: 0.5rem 0;
    }
    .meta-pill {
        display: inline-block; background: #e8f4fd;
        color: #0f3460; padding: 0.2rem 0.8rem;
        border-radius: 12px; font-size: 0.8rem; margin: 0.2rem;
    }
    .action-item {
        background: #eafaf1; border-left: 3px solid #27AE60;
        padding: 0.5rem 0.8rem; margin: 0.4rem 0; border-radius: 4px;
    }
    .missing-item {
        background: #fef9e7; border-left: 3px solid #F39C12;
        padding: 0.4rem 0.8rem; margin: 0.3rem 0; border-radius: 4px;
        font-size: 0.9rem;
    }
    .img-grid { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 0.5rem; }
    .conflict-note { color: #E74C3C; font-style: italic; }
    h2 { color: #0f3460; }
    h3 { color: #16213e; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def b64_to_pil(b64_str: str, ext: str) -> Image.Image | None:
    try:
        img_bytes = base64.b64decode(b64_str)
        return Image.open(BytesIO(img_bytes))
    except Exception:
        return None


def render_images(image_ids: list, image_store: dict, cols: int = 3):
    """Render a grid of images given their IDs and the image store."""
    valid = [(iid, image_store[iid]) for iid in image_ids if iid in image_store]
    if not valid:
        st.caption("🖼️ *Referenced images not available*")
        return

    grid_cols = st.columns(min(cols, len(valid)))
    for i, (iid, img_data) in enumerate(valid):
        pil_img = b64_to_pil(img_data["data"], img_data["ext"])
        if pil_img:
            with grid_cols[i % cols]:
                st.image(pil_img, caption=f"{img_data['source']} • p{img_data['page']}", use_container_width=True)


def severity_html(level: str) -> str:
    color = SEVERITY_COLORS.get(level, "#95A5A6")
    return f'<span class="severity-badge" style="background:{color}">{level}</span>'


def render_ddr(ddr: dict, image_store: dict):
    """Render the full DDR report."""
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="main-header">
        <h1>🏗️ Detailed Diagnostic Report</h1>
        <p style="opacity:0.8; margin:0">AI-Generated Property Inspection Analysis</p>
    </div>
    """, unsafe_allow_html=True)

    # ── 1. Property Issue Summary ──────────────────────────────────────────────
    st.markdown("## 1. Property Issue Summary")
    st.markdown(f"""
    <div class="section-card">
        <p style="font-size:1.05rem; line-height:1.7">{ddr.get('property_issue_summary', 'Not Available')}</p>
    </div>
    """, unsafe_allow_html=True)

    # ── 2. Area-wise Observations ──────────────────────────────────────────────
    st.markdown("## 2. Area-wise Observations")
    observations = ddr.get("area_observations", [])
    if not observations:
        st.info("No area observations found in report.")
    else:
        for obs in observations:
            with st.expander(f"📍 {obs.get('area_name', 'Unknown Area')}", expanded=True):
                col_left, col_right = st.columns([3, 2])

                with col_left:
                    st.markdown("**🔴 Negative Side (Impacted Area)**")
                    neg = obs.get("negative_side", "Not Available")
                    if "Conflict:" in neg:
                        st.markdown(f'<p class="conflict-note">{neg}</p>', unsafe_allow_html=True)
                    else:
                        st.markdown(neg)

                    st.markdown("**🟢 Positive Side (Source Area)**")
                    pos = obs.get("positive_side", "Not Available")
                    if "Conflict:" in pos:
                        st.markdown(f'<p class="conflict-note">{pos}</p>', unsafe_allow_html=True)
                    else:
                        st.markdown(pos)

                    # Thermal
                    thermal = obs.get("thermal_readings", "Not Available")
                    interp = obs.get("thermal_interpretation", "Not Available")
                    if thermal != "Not Available":
                        st.markdown(f"""
                        <div class="thermal-box">
                            🌡️ <b>Thermal Readings:</b> {thermal}<br>
                            📊 <b>Interpretation:</b> {interp}
                        </div>
                        """, unsafe_allow_html=True)

                with col_right:
                    img_ids = obs.get("image_ids", [])
                    if img_ids:
                        st.markdown(f"**📸 Evidence Photos** ({len(img_ids)} images)")
                        render_images(img_ids, image_store, cols=2)
                    else:
                        st.markdown("**📸 Evidence Photos**")
                        st.caption("Image Not Available")

    # ── 3. Probable Root Cause ─────────────────────────────────────────────────
    st.markdown("## 3. Probable Root Cause")
    st.markdown(f"""
    <div class="section-card">
        <p style="line-height:1.7">{ddr.get('probable_root_cause', 'Not Available')}</p>
    </div>
    """, unsafe_allow_html=True)

    # ── 4. Severity Assessment ─────────────────────────────────────────────────
    st.markdown("## 4. Severity Assessment")
    severity = ddr.get("severity_assessment", {})
    level = severity.get("level", "Not Available")
    reasoning = severity.get("reasoning", "Not Available")

    st.markdown(f"""
    <div class="section-card">
        {severity_html(level)}
        <p style="margin-top:0.8rem; line-height:1.7">{reasoning}</p>
    </div>
    """, unsafe_allow_html=True)

    # ── 5. Recommended Actions ─────────────────────────────────────────────────
    st.markdown("## 5. Recommended Actions")
    actions = ddr.get("recommended_actions", [])
    if actions:
        for i, action in enumerate(actions, 1):
            st.markdown(f"""
            <div class="action-item">✅ <b>Action {i}:</b> {action}</div>
            """, unsafe_allow_html=True)
    else:
        st.info("No recommended actions listed.")

    # ── 6. Additional Notes ────────────────────────────────────────────────────
    st.markdown("## 6. Additional Notes")
    notes = ddr.get("additional_notes", "Not Available")
    st.markdown(f"""
    <div class="section-card">
        <p style="line-height:1.7">{notes}</p>
    </div>
    """, unsafe_allow_html=True)

    # ── 7. Missing / Unclear Information ──────────────────────────────────────
    st.markdown("## 7. Missing or Unclear Information")
    missing = ddr.get("missing_or_unclear", [])
    if missing:
        for item in missing:
            st.markdown(f'<div class="missing-item">⚠️ {item}</div>', unsafe_allow_html=True)
    else:
        st.success("All required information was available in the provided documents.")

    # ── Error / Raw response (debug) ───────────────────────────────────────────
    if "error" in ddr:
        with st.expander("⚠️ Debug: Raw API Response"):
            st.error(ddr["error"])
            st.code(ddr.get("raw_response", ""))


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        help="Required to call Claude. Leave blank if ANTHROPIC_API_KEY env var is set.",
        placeholder="sk-ant-..."
    )
    backend_url = st.text_input("Backend URL", value=BACKEND_URL)

    st.markdown("---")
    st.markdown("### 📂 Upload Documents")
    inspection_file = st.file_uploader(
        "🔍 Inspection Report (PDF)",
        type=["pdf"],
        help="Site inspection document with area observations",
    )
    thermal_file = st.file_uploader(
        "🌡️ Thermal Report (PDF)",
        type=["pdf"],
        help="Thermal imaging document with temperature readings",
    )

    st.markdown("---")
    generate_btn = st.button("🚀 Generate DDR Report", use_container_width=True, type="primary")

    st.markdown("---")
    st.markdown("""
    <div style="font-size:0.8rem; color:#888">
        <b>How it works:</b><br>
        1. Upload both PDFs<br>
        2. System extracts text + images<br>
        3. AI merges and analyzes<br>
        4. DDR generated with image placement<br><br>
        <b>DDR Sections:</b><br>
        • Property Issue Summary<br>
        • Area-wise Observations<br>
        • Probable Root Cause<br>
        • Severity Assessment<br>
        • Recommended Actions<br>
        • Additional Notes<br>
        • Missing Information
    </div>
    """, unsafe_allow_html=True)


# ── Main content ──────────────────────────────────────────────────────────────
if not generate_btn:
    # Landing state
    st.markdown("""
    <div class="main-header">
        <h1>🏗️ DDR Report Generator</h1>
        <p style="opacity:0.8">AI-powered Detailed Diagnostic Report from inspection & thermal data</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**Step 1**\n\nUpload the Inspection Report PDF in the sidebar")
    with col2:
        st.info("**Step 2**\n\nUpload the Thermal Imaging Report PDF in the sidebar")
    with col3:
        st.info("**Step 3**\n\nClick 'Generate DDR Report' and wait ~30 seconds")

    st.markdown("---")
    st.markdown("""
    ### What this system does
    - Extracts text and images from both PDFs automatically  
    - Merges observations from inspection and thermal reports  
    - Avoids duplicate points across documents  
    - Flags missing or conflicting information explicitly  
    - Places relevant images under each area observation  
    - Generates a client-ready professional report  
    """)

elif generate_btn:
    if not inspection_file or not thermal_file:
        st.error("❌ Please upload both PDFs before generating the report.")
    else:
        with st.spinner("🔄 Processing PDFs and generating DDR... (this may take 30–60 seconds)"):
            try:
                # Health check first
                try:
                    health_resp = requests.get(f"{backend_url}/health", timeout=5)
                    if health_resp.status_code != 200:
                        st.error(f"Backend not responding at {backend_url}. Is FastAPI running?")
                        st.stop()
                except requests.exceptions.ConnectionError:
                    st.error(f"Cannot connect to backend at {backend_url}. Start with: `uvicorn main:app --reload` in /backend")
                    st.stop()

                # Send request
                files = {
                    "inspection_pdf": (inspection_file.name, inspection_file.getvalue(), "application/pdf"),
                    "thermal_pdf": (thermal_file.name, thermal_file.getvalue(), "application/pdf"),
                }
                data = {"api_key": api_key or ""}

                response = requests.post(
                    f"{backend_url}/generate-ddr",
                    files=files,
                    data=data,
                    timeout=180,
                )

                if response.status_code != 200:
                    err = response.json().get("detail", response.text)
                    st.error(f"❌ Backend error ({response.status_code}): {err}")
                    st.stop()

                result = response.json()
                ddr = result["ddr"]
                image_store = result["images"]
                meta = result.get("meta", {})

                # Show meta pills
                st.markdown(f"""
                <div style="margin-bottom:1rem">
                    <span class="meta-pill">📄 {meta.get('inspection_pages', '?')} inspection pages</span>
                    <span class="meta-pill">🌡️ {meta.get('thermal_pages', '?')} thermal pages</span>
                    <span class="meta-pill">🖼️ {meta.get('total_images_extracted', '?')} images extracted</span>
                    <span class="meta-pill">📌 {meta.get('images_referenced_in_report', '?')} images in report</span>
                </div>
                """, unsafe_allow_html=True)

                # Render the full DDR
                render_ddr(ddr, image_store)

                # Download JSON button
                import json
                st.markdown("---")
                st.download_button(
                    label="📥 Download DDR as JSON",
                    data=json.dumps(ddr, indent=2),
                    file_name="DDR_Report.json",
                    mime="application/json",
                )

            except requests.exceptions.Timeout:
                st.error("⏱️ Request timed out. The PDFs might be very large. Try again.")
            except Exception as e:
                st.error(f"❌ Unexpected error: {str(e)}")