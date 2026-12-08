"""A tiny API for the stand-lock example: an in-memory list of items. Invented, not a real project."""
from typing import List

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="fastapi-docker example")
ITEMS: List[str] = []


class Item(BaseModel):
    title: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/items")
def list_items():
    return {"items": ITEMS}


@app.post("/items", status_code=201)
def add_item(item: Item):
    ITEMS.append(item.title)
    return {"items": ITEMS}
