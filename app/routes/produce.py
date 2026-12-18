import secrets

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from ..db import PRODUCE_FILE, iso_now, load_json, save_json
from ..errors import ApiError
from ..helpers import read_json
from ..security import get_current_user

router = APIRouter()


@router.get("/produce")
async def list_produce(current_user: dict = Depends(get_current_user)):
    all_items = load_json(PRODUCE_FILE)
    mine = [item for item in all_items if item.get("uid") == current_user.get("uid")]
    return {"produce": mine}


@router.post("/produce")
async def add_produce(request: Request, current_user: dict = Depends(get_current_user)):
    body = await read_json(request)
    name = body.get("name")
    quantity = body.get("quantity")

    if not name or quantity is None:
        raise ApiError(400, "name and quantity required")

    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ApiError(400, "quantity must be a non-negative number")
    if qty != qty or qty < 0:  # NaN or negative
        raise ApiError(400, "quantity must be a non-negative number")
    if qty.is_integer():
        qty = int(qty)

    item = {
        "id": secrets.token_hex(8),
        "uid": current_user.get("uid"),
        "name": str(name).strip(),
        "quantity": qty,
        "createdAt": iso_now(),
    }
    all_items = load_json(PRODUCE_FILE)
    all_items.append(item)
    save_json(PRODUCE_FILE, all_items)
    return JSONResponse(status_code=201, content={"item": item})


@router.delete("/produce/{item_id}")
async def delete_produce(item_id: str, current_user: dict = Depends(get_current_user)):
    all_items = load_json(PRODUCE_FILE)
    index = next(
        (
            i
            for i, item in enumerate(all_items)
            if item.get("id") == item_id and item.get("uid") == current_user.get("uid")
        ),
        -1,
    )
    if index == -1:
        raise ApiError(404, "Not found")

    all_items.pop(index)
    save_json(PRODUCE_FILE, all_items)
    return {"message": "Deleted"}
