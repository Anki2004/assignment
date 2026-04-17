# DDR Report Generator

AI-powered system that converts inspection + thermal PDF data into a structured Detailed Diagnostic Report (DDR).

## Stack
- **Backend**: FastAPI + PyMuPDF + Anthropic Claude API
- **Frontend**: Streamlit

## Setup

```bash
pip install -r requirements.txt
```

Set API key:
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Run

**Terminal 1 — Backend:**
```bash
cd backend
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
streamlit run app.py
```

Then open: http://localhost:8501

## How it works

1. Upload Inspection Report PDF + Thermal Report PDF via sidebar
2. Backend extracts text and images from both PDFs using PyMuPDF
3. Claude API merges both documents and generates structured DDR JSON
4. Frontend renders the DDR with embedded images in appropriate sections

## DDR Output Structure

| Section | Description |
|---------|-------------|
| Property Issue Summary | Executive overview of all issues |
| Area-wise Observations | Per-room findings with thermal data + images |
| Probable Root Cause | Unified cause analysis |
| Severity Assessment | Low / Moderate / High / Critical with reasoning |
| Recommended Actions | Prioritized fix list |
| Additional Notes | Any extra observations |
| Missing or Unclear | Gaps in provided data |

## Design Decisions

- Images < 5KB skipped (artifacts/icons)
- Only images referenced in report returned (keeps payload manageable)
- If no image references found → sample from each PDF shown
- Missing info → explicitly marked "Not Available"
- Conflicting data → flagged with "Conflict:" prefix
- System generalizes to similar inspection reports (not hardcoded to sample data)

## API Endpoints

```
GET  /health          → service status
POST /generate-ddr    → multipart: inspection_pdf, thermal_pdf, api_key
```
