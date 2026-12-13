"""
Purpose & Role: Shared FastAPI server for Daily Brew.
Serves FRONTEND/ static HTML/CSS/JS, /data JSON files, and /assets media,
plus exposes GET /api/products and POST /api/chat wired directly to
existing Part B baseline.py and optimized.py without modifying them.
"""

import glob
import json
import os
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import baseline
import optimized


FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "FRONTEND")
PRODUCTS_DIR = os.path.join(FRONTEND_DIR, "data", "products")

# Verified Groq openai/gpt-oss-120b pricing (USD / 1M tokens) & INR FX rate
INPUT_PRICE_PER_M_USD = 0.33
OUTPUT_PRICE_PER_M_USD = 0.71
USD_TO_INR = 92.50

app = FastAPI(title="Daily Brew Storefront & Brew Buddy API")

# Mount static directories cleanly under exact paths required by the storefront
app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")
app.mount("/data", StaticFiles(directory=os.path.join(FRONTEND_DIR, "data")), name="data")
app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    market: str = Field(default="in")
    mode: str = Field(default="improved")


def _compute_cost_inr(input_tokens: int, output_tokens: int) -> float:
    usd = ((input_tokens * INPUT_PRICE_PER_M_USD) + (output_tokens * OUTPUT_PRICE_PER_M_USD)) / 1_000_000.0
    return round(usd * USD_TO_INR, 4)


@app.get("/api/products")
def list_products() -> List[Dict[str, Any]]:
    """Return all product JSON objects from FRONTEND/data/products/*.json."""
    files = sorted(glob.glob(os.path.join(PRODUCTS_DIR, "*.json")))
    order_path = os.path.join(PRODUCTS_DIR, "index.json")
    preferred_order: List[str] = []
    if os.path.exists(order_path):
        try:
            with open(order_path, "r", encoding="utf-8") as fh:
                preferred_order = json.load(fh)
        except Exception:
            preferred_order = []

    items: List[Dict[str, Any]] = []
    for path in files:
        if os.path.basename(path) == "index.json":
            continue
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and data.get("id"):
            items.append(data)

    if preferred_order:
        items.sort(
            key=lambda p: (
                preferred_order.index(p["id"]) if p["id"] in preferred_order else 999,
                p.get("name", ""),
            )
        )
    return items


@app.post("/api/chat")
def chat_endpoint(payload: ChatRequest) -> Dict[str, Any]:
    """
    Route customer query to Part B baseline.py or optimized.py and return
    reply + telemetry debug strip (route, kb_ids, tokens, cost, latency).
    """
    question = payload.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    mode = (payload.mode or "improved").strip().lower()
    market = (payload.market or "in").strip().lower()

    try:
        if mode == "baseline":
            res = baseline.answer(question)
            in_tok = int(res.get("input_tokens", 0))
            out_tok = int(res.get("output_tokens", 0))
            return {
                "reply": res["answer"],
                "route": "baseline_full_kb",
                "kb_ids": ["all_17_kb_files"],
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "cost_inr": _compute_cost_inr(in_tok, out_tok),
                "latency_s": res.get("latency_s", 0.0),
                "mode": "baseline",
                "market": market,
            }

        res = optimized.answer(question)
        in_tok = int(res.get("input_tokens", 0))
        out_tok = int(res.get("output_tokens", 0))
        cache_status = res.get("cache_status", "miss")
        route = (
            "cache_hit"
            if res.get("cache_hit")
            else ("dynamic_bypass_tfidf" if cache_status == "bypass_dynamic" else "tfidf_retrieval")
        )
        return {
            "reply": res["answer"],
            "route": route,
            "kb_ids": res.get("retrieved_ids", []),
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "cost_inr": _compute_cost_inr(in_tok, out_tok),
            "latency_s": res.get("latency_s", 0.0),
            "mode": "improved",
            "market": market,
        }
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Brew Buddy error: {exc}") from exc


def _serve_html(filename: str) -> FileResponse:
    path = os.path.join(FRONTEND_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Page not found")
    return FileResponse(path, media_type="text/html; charset=utf-8")


ALLOWED_PAGES = {
    "index",
    "shop",
    "product",
    "brew-guide",
    "about",
    "contact",
    "auth",
    "cart",
    "checkout",
}


@app.get("/")
def home_page() -> FileResponse:
    return _serve_html("index.html")


@app.get("/{page_name}.html")
def html_page_legacy(page_name: str) -> FileResponse:
    if page_name not in ALLOWED_PAGES:
        raise HTTPException(status_code=404, detail="Page not found")
    return _serve_html(f"{page_name}.html")


@app.get("/{page_name}")
def clean_page(page_name: str) -> FileResponse:
    if page_name not in ALLOWED_PAGES:
        raise HTTPException(status_code=404, detail="Page not found")
    return _serve_html(f"{page_name}.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
