import os

import httpx

from .errors import GroqError

GROQ_BASE = "https://api.groq.com/openai/v1"

TEXT_MODEL = "openai/gpt-oss-120b"
VISION_MODEL = "qwen/qwen3.8-27b"


def get_key() -> str:
    key = os.getenv("GROQ_API_KEY")
    if not key or key.startswith("YOUR_"):
        raise GroqError(
            "GROQ_API_KEY is not set. Get a free key at https://console.groq.com/keys and add it to .env"
        )
    return key


def normalise_messages(messages) -> list:
    """Normalise Gemini-style contents[] or OpenAI-style messages[] for Groq."""
    if not isinstance(messages, list) or not messages:
        return []

    first = messages[0]
    if not isinstance(first, dict):
        return []

    # Already OpenAI format: [{ role, content }]
    if first.get("role") and isinstance(first.get("content"), str):
        return messages

    # Gemini format: [{ role, parts: [{ text }] }] or [{ parts: [{ text }] }]
    normalised = []
    for message in messages:
        if not isinstance(message, dict):
            continue
        parts = message.get("parts") or []
        text = "".join(str(part.get("text", "")) for part in parts if isinstance(part, dict))
        role = "assistant" if message.get("role") == "model" else "user"
        normalised.append({"role": role, "content": text})
    return normalised


async def _chat_completion(body: dict, error_label: str, empty_message: str) -> str:
    api_key = get_key()

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{GROQ_BASE}/chat/completions",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                json=body,
            )
    except httpx.HTTPError as exc:
        raise GroqError(f"Groq API error: {exc}") from exc

    if response.status_code >= 400:
        raise GroqError(f"{error_label} {response.status_code}: {response.text}")

    try:
        data = response.json()
    except Exception as exc:
        raise GroqError(f"{error_label}: invalid JSON response") from exc

    choices = data.get("choices") or []
    message = choices[0].get("message") if choices and isinstance(choices[0], dict) else None
    text = message.get("content") if isinstance(message, dict) else None
    if not text:
        raise GroqError(empty_message)
    return text


async def generate_content(messages, options: dict | None = None) -> str:
    options = options or {}
    body = {
        "model": options.get("model") or TEXT_MODEL,
        "messages": normalise_messages(messages),
        "temperature": options["temperature"] if options.get("temperature") is not None else 0.7,
        "max_tokens": options["max_tokens"] if options.get("max_tokens") is not None else 1024,
    }
    return await _chat_completion(body, "Groq API error", "Groq returned an empty response.")


async def generate_vision_content(messages, options: dict | None = None) -> str:
    options = options or {}
    body = {
        "model": options.get("model") or VISION_MODEL,
        "messages": messages,
        "temperature": options["temperature"] if options.get("temperature") is not None else 0.3,
        "max_tokens": options["max_tokens"] if options.get("max_tokens") is not None else 1024,
    }
    return await _chat_completion(body, "Groq Vision API error", "Groq Vision returned an empty response.")


def user_message(prompt: str) -> list:
    return [{"role": "user", "content": prompt}]


def image_message(prompt: str, base64_data: str, mime_type: str) -> list:
    return [
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{base64_data}"}},
                {"type": "text", "text": prompt},
            ],
        }
    ]
