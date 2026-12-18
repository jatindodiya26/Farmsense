import base64
import json
import re

from fastapi import APIRouter, Request

from ..config import MAX_IMAGE_BYTES
from ..errors import ApiError
from ..groq_client import (
    generate_content,
    generate_vision_content,
    image_message,
    user_message,
)
from ..helpers import read_json

router = APIRouter()

DIAGNOSIS_PROMPT = (
    "Analyze this crop image. Identify crop, health status, diagnosis, "
    "severity (Mild/Moderate/Severe), and 3-5 treatment steps."
)


@router.post("/generateContent")
async def generate_content_route(request: Request):
    body = await read_json(request)
    contents = body.get("contents")
    if contents is None:
        contents = body.get("messages", [])
    text = await generate_content(contents)
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


@router.post("/advisory")
async def advisory(request: Request):
    body = await read_json(request)
    question = body.get("question")
    crop = body.get("crop")
    if not question:
        raise ApiError(400, "question required")

    crop_part = f" Crop: {crop}." if crop else ""
    prompt = f"You are an expert Indian agricultural advisor.{crop_part} Question: {question}"
    advice = await generate_content(user_message(prompt), {"temperature": 0.6})
    return {"advice": advice}


@router.post("/market")
async def market(request: Request):
    body = await read_json(request)
    crop = body.get("crop")
    if not crop:
        raise ApiError(400, "crop required")

    prompt = f"Market analysis for {crop} in India. Include MSP, demand, best mandis, price trend, selling tips."
    insights = await generate_content(user_message(prompt), {"temperature": 0.5})
    return {"insights": insights}


@router.post("/tasks")
async def tasks(request: Request):
    body = await read_json(request)
    crop = body.get("crop")
    if not crop:
        raise ApiError(400, "crop required")

    prompt = (
        f"7-day task calendar for {crop}. Return ONLY a JSON array, each object has "
        '"day" (number) and "tasks" (string array). No markdown.'
    )
    raw = await generate_content(user_message(prompt), {"temperature": 0.3})

    clean = re.sub(r"```json|```", "", raw).strip()
    try:
        parsed = json.loads(clean)
    except Exception:
        return {"raw": raw}
    return {"tasks": parsed}


@router.post("/image/analyze")
async def analyze_image(request: Request):
    content_type = request.headers.get("content-type", "").lower()
    base64_data = None
    mime_type = None

    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        try:
            form = await request.form()
        except Exception:
            form = {}
        uploaded = form.get("image")
        if uploaded is not None and hasattr(uploaded, "read"):
            data = await uploaded.read(MAX_IMAGE_BYTES + 1)
            if len(data) > MAX_IMAGE_BYTES:
                raise ApiError(413, "Image too large. Maximum size is 10MB.")
            base64_data = base64.b64encode(data).decode("ascii")
            mime_type = getattr(uploaded, "content_type", None) or "image/jpeg"
        elif isinstance(uploaded, str) and uploaded:
            base64_data = uploaded
            form_mime = form.get("mimeType")
            mime_type = form_mime if isinstance(form_mime, str) and form_mime else "image/jpeg"
    else:
        body = await read_json(request)
        base64_data = body.get("image")
        mime_type = body.get("mimeType") or "image/jpeg"

    if not base64_data:
        raise ApiError(400, "image required")

    messages = image_message(DIAGNOSIS_PROMPT, str(base64_data), str(mime_type or "image/jpeg"))
    diagnosis = await generate_vision_content(messages, {"temperature": 0.3})
    return {"diagnosis": diagnosis}
