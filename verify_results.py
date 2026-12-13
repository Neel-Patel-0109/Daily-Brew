"""
Purpose & Role: Independent 4-pass metric verification tool for Step 5 (Daily Brew).
Reads raw per-question records from eval/results.json and manual verdicts from
eval/manual_scores.md, independently recalculates averages and INR cost per 1,000
questions using raw totals (never rounded averages), verifies cross-checks, and
audits the final comparison table in README.md.
"""

import argparse
import json
import re
from typing import Any, Dict, List, Tuple


RESULTS_PATH = "eval/results.json"
MANUAL_SCORES_PATH = "eval/manual_scores.md"
README_PATH = "README.md"


def _parse_manual_scores(path: str = MANUAL_SCORES_PATH) -> Tuple[int, int]:
    """Parse per-question GOOD/BAD verdicts from eval/manual_scores.md."""
    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()

    pattern = re.compile(
        r"^\|\s*\*\*Q\d{2}\*\*\s*\|[^|]+\|\s*\*\*(GOOD|BAD)\*\*\s*\|[^|]+\|\s*\*\*(GOOD|BAD)\*\*\s*\|",
        re.MULTILINE,
    )
    matches = pattern.findall(content)
    if len(matches) != 15:
        raise ValueError(f"Expected 15 manual score rows in {path}, found {len(matches)}.")

    base_good = sum(1 for base_v, _ in matches if base_v == "GOOD")
    imp_good = sum(1 for _, imp_v in matches if imp_v == "GOOD")
    return base_good, imp_good


def _compute_metrics_from_totals(
    records: List[Dict[str, Any]],
    in_price_per_m: float,
    out_price_per_m: float,
    usd_to_inr: float,
) -> Dict[str, Any]:
    """Independently compute metrics using exact raw totals, rounding only for display."""
    n = len(records)
    total_in = sum(int(r["input_tokens"]) for r in records)
    total_out = sum(int(r["output_tokens"]) for r in records)
    total_lat = sum(float(r["latency_s"]) for r in records)

    avg_in_exact = total_in / n
    avg_out_exact = total_out / n
    avg_lat_exact = total_lat / n

    total_cost_usd = (
        (total_in * in_price_per_m) + (total_out * out_price_per_m)
    ) / 1_000_000.0
    cost_per_1000_usd = (total_cost_usd / n) * 1000.0
    cost_per_1000_inr = cost_per_1000_usd * usd_to_inr

    return {
        "n": n,
        "total_in": total_in,
        "total_out": total_out,
        "total_lat": total_lat,
        "avg_in_exact": avg_in_exact,
        "avg_out_exact": avg_out_exact,
        "avg_lat_exact": avg_lat_exact,
        "total_cost_usd": total_cost_usd,
        "cost_per_1000_usd": cost_per_1000_usd,
        "cost_per_1000_inr": cost_per_1000_inr,
        "display": {
            "avg_in": round(avg_in_exact),
            "avg_out": round(avg_out_exact),
            "cost_1000_inr": round(cost_per_1000_inr, 2),
            "avg_lat": round(avg_lat_exact, 2),
        },
    }


def run_passes(check_readme: bool = False) -> Dict[str, Any]:
    with open(RESULTS_PATH, "r", encoding="utf-8") as fh:
        raw = json.load(fh)

    meta = raw["metadata"]
    pricing = meta["pricing"]
    in_price = float(pricing["input_usd_per_1m"])
    out_price = float(pricing["output_usd_per_1m"])
    fx_rate = float(pricing["usd_to_inr"])

    base_recs = raw["baseline"]
    imp_recs = raw["improved"]

    # --- PASS 1: Raw data verification ---
    assert len(base_recs) == 15, f"Baseline count={len(base_recs)}"
    assert len(imp_recs) == 15, f"Improved count={len(imp_recs)}"
    assert [r["question_id"] for r in base_recs] == [f"Q{i:02d}" for i in range(1, 16)]
    assert [r["question_id"] for r in imp_recs] == [f"Q{i:02d}" for i in range(1, 16)]
    assert [r["question"] for r in base_recs] == [r["question"] for r in imp_recs]
    assert all(r["success"] is True and r["error"] is None for r in base_recs)
    assert all(r["success"] is True and r["error"] is None for r in imp_recs)
    assert all(r["model"] == meta["model"] for r in base_recs + imp_recs)
    assert all(r["cache_hit"] is False for r in imp_recs), "Cache hit leaked into official comparison!"
    assert all(
        isinstance(r["input_tokens"], int) and isinstance(r["output_tokens"], int)
        for r in base_recs + imp_recs
    )

    with open("results_baseline.json", "r", encoding="utf-8") as fh:
        rb = json.load(fh)
    with open("results_optimized.json", "r", encoding="utf-8") as fh:
        ro = json.load(fh)
    assert len(rb) == 15 and len(ro) == 15
    assert [r["answer"] for r in rb] == [r["answer"] for r in base_recs]
    assert [r["answer"] for r in ro] == [r["answer"] for r in imp_recs]
    print("PASS 1 (Raw data verification): PASSED (15/15 Baseline & 15/15 Improved, 0 failures, 0 cache hits)")

    # --- PASS 2: Independent mathematical recalculation ---
    base_calc = _compute_metrics_from_totals(base_recs, in_price, out_price, fx_rate)
    imp_calc = _compute_metrics_from_totals(imp_recs, in_price, out_price, fx_rate)
    base_good, imp_good = _parse_manual_scores()
    print(
        f"PASS 2 (Independent recalculation): "
        f"Baseline={base_calc['display']} good={base_good}/15 | "
        f"Improved={imp_calc['display']} good={imp_good}/15"
    )

    # --- PASS 3: Cross-check and consistency ---
    # Recompute cost per 1,000 independently from sum of per-question USD costs
    base_sum_per_q_usd = sum(
        ((r["input_tokens"] * in_price) + (r["output_tokens"] * out_price)) / 1_000_000.0
        for r in base_recs
    )
    imp_sum_per_q_usd = sum(
        ((r["input_tokens"] * in_price) + (r["output_tokens"] * out_price)) / 1_000_000.0
        for r in imp_recs
    )
    assert abs(base_sum_per_q_usd - base_calc["total_cost_usd"]) < 1e-12
    assert abs(imp_sum_per_q_usd - imp_calc["total_cost_usd"]) < 1e-12
    assert base_calc["avg_in_exact"] > imp_calc["avg_in_exact"]
    assert abs((base_calc["total_in"] / 15) - base_calc["avg_in_exact"]) < 1e-12
    assert abs((imp_calc["total_in"] / 15) - imp_calc["avg_in_exact"]) < 1e-12
    print("PASS 3 (Cross-check & unit consistency): PASSED")

    # --- PASS 4: Final README audit ---
    if check_readme:
        with open(README_PATH, "r", encoding="utf-8") as fh:
            readme_text = fh.read()

        row_pattern = re.compile(
            r"^\|\s*(Baseline|Improved)\s*\|\s*([0-9,]+)\s*\|\s*([0-9,]+)\s*\|\s*₹?\s*([0-9,.]+)\s*\|\s*([0-9.]+)\s*\|\s*(\d+)\s*/\s*15\s*\|",
            re.MULTILINE,
        )
        rows = {m[0]: m[1:] for m in row_pattern.findall(readme_text)}
        assert set(rows.keys()) == {"Baseline", "Improved"}, f"README table rows missing: {rows}"

        def _check_row(name: str, calc: Dict[str, Any], good_cnt: int) -> None:
            r_in, r_out, r_cost, r_lat, r_good = rows[name]
            assert int(r_in.replace(",", "")) == calc["display"]["avg_in"]
            assert int(r_out.replace(",", "")) == calc["display"]["avg_out"]
            assert f"{float(r_cost.replace(',', '')):.2f}" == f"{calc['display']['cost_1000_inr']:.2f}"
            assert f"{float(r_lat):.2f}" == f"{calc['display']['avg_lat']:.2f}"
            assert int(r_good) == good_cnt

        _check_row("Baseline", base_calc, base_good)
        _check_row("Improved", imp_calc, imp_good)
        assert meta["model"] in readme_text
        print("PASS 4 (Final README audit): PASSED (All displayed cells match raw totals)")

    return {
        "baseline": base_calc,
        "improved": imp_calc,
        "manual_scores": {"baseline": base_good, "improved": imp_good},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify Step 5 evaluation metrics across 4 passes.")
    parser.add_argument("--check-readme", action="store_true", help="Also run Pass 4 README audit.")
    args = parser.parse_args()
    out = run_passes(check_readme=args.check_readme)
    print(json.dumps(out, indent=2))
