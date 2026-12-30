#!/usr/bin/env python3
"""Tolmol evaluation runner."""

import json
import sys
import time
from pathlib import Path
from typing import Dict, Any, List

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.tolmol.server import search_products, compare_basket


def run_compare_eval(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Run compare_basket and parse result."""
    items_json = json.dumps(items)
    start = time.time()
    result = compare_basket(items_json)
    elapsed = time.time() - start

    try:
        data = json.loads(result[0].text)
    except (json.JSONDecodeError, IndexError):
        data = {"error": "Failed to parse response"}

    return {
        "result": data,
        "latency_ms": round(elapsed * 1000, 2)
    }


def evaluate_case(case: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate a single test case."""
    case_id = case["id"]
    items = case["items"]
    expected = case["expected"]

    result = {
        "id": case_id,
        "passed": True,
        "checks": {},
        "latency_ms": 0
    }

    # Run compare_basket
    eval_result = run_compare_eval(items)
    result["latency_ms"] = eval_result["latency_ms"]
    response = eval_result["result"]

    # Check for errors
    if "error" in response:
        error_msg = response["error"]
        if expected.get("valid_qty") is False:
            if "error_contains" in expected:
                result["checks"]["qty_error"] = expected["error_contains"] in error_msg
                if not result["checks"]["qty_error"]:
                    result["passed"] = False
            else:
                result["checks"]["qty_error"] = True
        elif expected.get("valid_total") is False:
            if "error_contains" in expected:
                result["checks"]["total_error"] = expected["error_contains"] in error_msg
                if not result["checks"]["total_error"]:
                    result["passed"] = False
            else:
                result["checks"]["total_error"] = True
        elif expected.get("sanitized"):
            # Should still return results (sanitized query falls back to milk fixture)
            result["checks"]["returns_results"] = "quotes" in response or len(response.get("results", [])) > 0
            if not result["checks"]["returns_results"]:
                result["passed"] = False
        else:
            result["passed"] = False
            result["checks"]["unexpected_error"] = response["error"]
        return result

    # Check quotes exist
    if "quotes" not in response:
        result["passed"] = False
        result["checks"]["quotes_missing"] = True
        return result

    quotes = response["quotes"]
    if len(quotes) < 2:
        result["passed"] = False
        result["checks"]["insufficient_quotes"] = True
        return result

    # Find zepto and swiggy quotes
    zepto_quote = next((q for q in quotes if q["platform"] == "zepto"), None)
    swiggy_quote = next((q for q in quotes if q["platform"] == "swiggy"), None)

    if not zepto_quote or not swiggy_quote:
        result["passed"] = False
        result["checks"]["platform_missing"] = True
        return result

    zepto_total = zepto_quote["total_paise"]
    swiggy_total = swiggy_quote["total_paise"]

    # Check exact totals
    if "zepto_total" in expected:
        result["checks"]["zepto_exact"] = zepto_total == expected["zepto_total"]
        if not result["checks"]["zepto_exact"]:
            result["passed"] = False
    if "swiggy_total" in expected:
        result["checks"]["swiggy_exact"] = swiggy_total == expected["swiggy_total"]
        if not result["checks"]["swiggy_exact"]:
            result["passed"] = False

    # Check cheapest
    if "zepto_cheaper" in expected:
        is_zepto_cheaper = zepto_total < swiggy_total
        result["checks"]["zepto_cheaper"] = is_zepto_cheaper == expected["zepto_cheaper"]
        if not result["checks"]["zepto_cheaper"]:
            result["passed"] = False

    # Check picks
    if "picks" in response:
        picks = response["picks"]
        if picks.get("cheapest"):
            cheapest_platform = picks["cheapest"]["platform"]
            actual_cheapest = "zepto" if zepto_total < swiggy_total else "swiggy"
            result["checks"]["cheapest_pick"] = cheapest_platform == actual_cheapest
            if not result["checks"]["cheapest_pick"]:
                result["passed"] = False

    return result


def main():
    dataset_path = Path(__file__).parent.parent / "dataset.json"
    with open(dataset_path) as f:
        dataset = json.load(f)

    cases = dataset["cases"]
    print(f"Running {len(cases)} eval cases...\n")

    results = []
    total_latency = 0
    passed = 0

    for case in cases:
        result = evaluate_case(case)
        results.append(result)
        total_latency += result["latency_ms"]
        if result["passed"]:
            passed += 1
            status = "✓ PASS"
        else:
            status = "✗ FAIL"
        print(f"{status} {case['id']} ({result['latency_ms']:.1f}ms)")
        if not result["passed"]:
            for check, value in result["checks"].items():
                if not value:
                    print(f"    Failed check: {check}")

    print(f"\n{'='*50}")
    print(f"Results: {passed}/{len(cases)} passed ({passed/len(cases)*100:.1f}%)")
    print(f"Average latency: {total_latency/len(cases):.1f}ms")
    print(f"Total latency: {total_latency:.1f}ms")

    # Save detailed results
    output_path = Path(__file__).parent.parent / "results" / f"eval_{int(time.time())}.json"
    output_path.parent.mkdir(exist_ok=True)
    with open(output_path, "w") as f:
        json.dump({
            "summary": {
                "total": len(cases),
                "passed": passed,
                "failed": len(cases) - passed,
                "pass_rate": passed / len(cases),
                "avg_latency_ms": total_latency / len(cases),
                "total_latency_ms": total_latency
            },
            "results": results
        }, f, indent=2)
    print(f"\nDetailed results saved to {output_path}")

    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    import time
    sys.exit(main())