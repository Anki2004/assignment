import json
from openai import OpenAI

SYSTEM_PROMPT = """You are a senior building inspection analyst generating a Detailed Diagnostic Report (DDR) for a client.

STRICT RULES:
1. ONLY use facts present in the provided documents. Do NOT invent anything.
2. If information is missing → write exactly "Not Available"
3. If information conflicts between documents → explicitly note: "Conflict: [details]"
4. Use simple, client-friendly language. Avoid excessive technical jargon.
5. For image_ids: assign ONLY image IDs from the provided manifest where they are logically relevant to that area/section. Use your best judgment based on page numbers and context.
6. Return ONLY valid JSON. No markdown, no backticks, no preamble.

OUTPUT FORMAT (strict JSON):
{
  "property_issue_summary": "2-3 sentence executive summary of all issues found",
  "area_observations": [
    {
      "area_name": "string (e.g., Hall, Bedroom, Master Bedroom, Kitchen, Parking Area, Common Bathroom, External Wall)",
      "negative_side": "what was observed on the affected/impacted side",
      "positive_side": "what was found on the source/exposed side",
      "thermal_readings": "temperature hotspot/coldspot values if available, else Not Available",
      "thermal_interpretation": "what the thermal data indicates, else Not Available",
      "image_ids": ["list of relevant image IDs from the manifest"]
    }
  ],
  "probable_root_cause": "unified explanation of likely causes across all issues",
  "severity_assessment": {
    "level": "one of: Low | Moderate | High | Critical",
    "reasoning": "explain why this severity level was assigned based on evidence"
  },
  "recommended_actions": [
    "action 1",
    "action 2"
  ],
  "additional_notes": "any other relevant observations not covered above",
  "missing_or_unclear": [
    "item that was missing or unclear"
  ]
}"""


def generate_ddr(
    inspection_text: str,
    thermal_text: str,
    image_manifest: str,
    api_key: str | None = None,
) -> dict:
    """
    Call OpenAI API to generate structured DDR from extracted PDF text.
    Returns parsed DDR dict.
    """
    client = OpenAI(api_key=api_key) if api_key else OpenAI()

    user_prompt = f"""Below are the contents extracted from two inspection documents. Generate the DDR report as JSON.

==============================
INSPECTION REPORT (Site observations, impacted areas, checklist findings):
==============================
{inspection_text[:12000]}

==============================
THERMAL IMAGING REPORT (Temperature readings and thermal findings):
==============================
{thermal_text[:8000]}

==============================
AVAILABLE IMAGE IDs (assign these to relevant sections in your JSON response):
==============================
{image_manifest}

Now generate the complete DDR JSON as specified. Merge both documents logically. Do not duplicate points. Flag any missing or conflicting data."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=4096,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown fences if model added them
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        # Return error structure so frontend can show it
        return {
            "error": f"JSON parse failed: {str(e)}",
            "raw_response": raw[:2000],
            "property_issue_summary": "Report generation encountered a parsing error. See raw_response.",
            "area_observations": [],
            "probable_root_cause": "Not Available",
            "severity_assessment": {"level": "Not Available", "reasoning": "Not Available"},
            "recommended_actions": [],
            "additional_notes": "Not Available",
            "missing_or_unclear": ["Full report could not be parsed"],
        }