from fastapi import Request


async def read_json(request: Request) -> dict:
    """Read a JSON object body. Return {} for empty or invalid bodies."""
    try:
        data = await request.json()
    except Exception:
        data = {}
    return data if isinstance(data, dict) else {}
