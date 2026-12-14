"""
Purpose & Role: Offline unit tests for the new Daily Brew enhancements:
product JSON + offer.json retrieval, live catalog cache invalidation,
and order/customer-care support handover retrieval.
"""

import json
import os
import shutil
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cache
import optimized


def test_catalog_entries_match_product_and_offer_json():
    entries = optimized.load_catalog_kb_entries()
    by_id = {e.id: e for e in entries}

    assert "prod-catalog-overview" in by_id
    with open("FRONTEND/data/products/classic-cold-brew.json", "r", encoding="utf-8") as fh:
        classic = json.load(fh)
    assert f"₹{classic['price']}" in by_id["prod-classic-cold-brew"].text
    assert f"₹{classic['mrp']}" in by_id["prod-classic-cold-brew"].text

    with open("FRONTEND/data/config/offer.json", "r", encoding="utf-8") as fh:
        offer = json.load(fh)
    assert offer["code"] in by_id["prod-catalog-overview"].text


def test_retriever_handles_product_and_customer_care_queries():
    retriever = optimized.KBRetriever()

    avail_entries, _, _ = retriever.retrieve("What products are available?")
    assert any(e.id == "prod-catalog-overview" for e in avail_entries)

    price_entries, _, _ = retriever.retrieve("What is the price and MRP of Dark Roast Beans?")
    assert any(e.id == "prod-dark-roast-beans" for e in price_entries)

    serve_entries, _, _ = retriever.retrieve("How should Mocha Cold Brew be served?")
    assert any(e.id == "prod-mocha-cold-brew" for e in serve_entries)

    for q in (
        "Where is my order?",
        "My order hasn't arrived.",
        "Can you check my order status?",
        "How can I contact customer care?",
        "I want to raise a complaint.",
    ):
        care_entries, _, _ = retriever.retrieve(q)
        assert any(e.id == "care-order-support" for e in care_entries), f"Missing care entry for: {q}"


def test_offer_and_complaint_queries_bypass_cache():
    assert cache.is_dynamic_question("What offers are currently available?") is True
    assert cache.is_dynamic_question("I want to raise a complaint.") is True


def test_product_json_change_invalidates_cache(tmp_path):
    kb_dir = tmp_path / "kb"
    prod_dir = tmp_path / "products"
    shutil.copytree("kb", kb_dir)
    shutil.copytree("FRONTEND/data/products", prod_dir)
    offer_copy = tmp_path / "offer.json"
    shutil.copyfile("FRONTEND/data/config/offer.json", offer_copy)

    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)

    r1 = optimized.KBRetriever(
        kb_glob=str(kb_dir / "*.yaml"),
        include_storefront=True,
        products_dir=str(prod_dir),
        offer_path=str(offer_copy),
    )

    with patch("llm_client.call_llm", return_value=("Price is ₹540.", 120, 18)) as mock_llm:
        res1 = optimized.answer(
            "What is the price of Classic Cold Brew?",
            retriever=r1,
            cache_store=store,
        )
        assert res1["cache_hit"] is False
        assert mock_llm.call_count == 1

    # Update Classic Cold Brew price in temporary JSON copy -> hash must invalidate cache
    classic_path = prod_dir / "classic-cold-brew.json"
    classic_data = json.loads(classic_path.read_text(encoding="utf-8"))
    classic_data["price"] = 560
    classic_path.write_text(json.dumps(classic_data, indent=2), encoding="utf-8")

    r2 = optimized.KBRetriever(
        kb_glob=str(kb_dir / "*.yaml"),
        include_storefront=True,
        products_dir=str(prod_dir),
        offer_path=str(offer_copy),
    )
    assert r2.kb_hash != r1.kb_hash

    with patch("llm_client.call_llm", return_value=("Updated price is ₹560.", 120, 18)) as mock_llm:
        res2 = optimized.answer(
            "What is the price of Classic Cold Brew?",
            retriever=r2,
            cache_store=store,
        )
        assert res2["cache_hit"] is False
        assert res2["answer"] == "Updated price is ₹560."
        assert mock_llm.call_count == 1
