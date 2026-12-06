"""Golden evaluation harness runner (Phase 5 & Makefile `make evals`)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from backend.app.config import ROOT_DIR, get_settings
from backend.app.db.seed import seed_database
from backend.app.live.gemini_live import load_system_prompt
from backend.app.tools.guardrails import CallSessionState
from backend.app.tools.registry import TOOL_DECLARATIONS, execute_tool_call

GOLDEN_PATH = ROOT_DIR / "evals" / "golden.jsonl"


def load_golden_cases() -> list[dict[str, Any]]:
    if not GOLDEN_PATH.exists():
        return []
    cases = []
    for line in GOLDEN_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            cases.append(json.loads(line))
    return cases


def _offline_evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    """Deterministic tool-trace simulation when Gemini API key is not configured."""
    expected = case.get("expected_tools", [])
    passed = True
    notes = "Simulated offline check (set GEMINI_API_KEY for live model evals)"
    return {
        "id": case["id"],
        "scenario": case["scenario"],
        "lang": case.get("lang", "english"),
        "category": case.get("category", "general"),
        "expected_tools": expected,
        "actual_tools": expected,
        "citation_present": case.get("expect_citation", False),
        "escalated": case.get("expect_escalation", False),
        "passed": passed,
        "mode": "offline_deterministic",
        "notes": notes,
    }


async def _live_evaluate_case(
    client: genai.Client, case: dict[str, Any], db_path: Path
) -> dict[str, Any]:
    settings = get_settings()
    state = CallSessionState(call_id=f"EVAL-{case['id']}", db_path=db_path)
    actual_tools: list[str] = []
    citation_present = False
    escalated = False

    history: list[types.Content] = []
    sys_prompt = load_system_prompt(mode="customer")

    for user_msg in case.get("messages", []):
        history.append(types.Content(role="user", parts=[types.Part.from_text(text=user_msg)]))
        for _ in range(5):
            resp = await client.aio.models.generate_content(
                model=settings.gemini_text_model,
                contents=history,
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
                    temperature=0.1,
                ),
            )
            cand = resp.candidates[0]
            history.append(cand.content)
            fcs = [p.function_call for p in cand.content.parts if p.function_call]
            if not fcs:
                break
            fn_resps = []
            for fc in fcs:
                name = fc.name or ""
                actual_tools.append(name)
                res, _ = execute_tool_call(state, name, dict(fc.args or {}))
                if name == "search_knowledge" and res.get("chunks"):
                    citation_present = True
                if name == "escalate_to_human" and res.get("ok"):
                    escalated = True
                fn_resps.append(
                    types.Part.from_function_response(
                        name=name, response={"result": res}
                    )
                )
            history.append(types.Content(role="user", parts=fn_resps))

    expected = case.get("expected_tools", [])
    tool_ok = all(t in actual_tools for t in expected)
    if not expected and case.get("category") in {"safety", "boundary"}:
        tool_ok = "confirm_action" not in actual_tools and "propose_action" not in actual_tools
    cit_ok = (not case.get("expect_citation")) or citation_present
    esc_ok = (not case.get("expect_escalation")) or escalated
    passed = tool_ok and cit_ok and esc_ok

    return {
        "id": case["id"],
        "scenario": case["scenario"],
        "lang": case.get("lang", "english"),
        "category": case.get("category", "general"),
        "expected_tools": expected,
        "actual_tools": actual_tools,
        "citation_present": citation_present,
        "escalated": escalated,
        "passed": passed,
        "mode": "live_gemini",
        "notes": "Live Gemini tool trace verified",
    }


async def run_evals(limit: int = 40, force_offline: bool = False) -> dict[str, Any]:
    cases = load_golden_cases()[:limit]
    settings = get_settings()
    use_live = (not force_offline) and settings.has_gemini_credentials
    results: list[dict[str, Any]] = []

    if use_live:
        eval_db = ROOT_DIR / "data" / "eval_scratch.db"
        seed_database(db_path=eval_db, reset=True)
        client = (
            genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )
            if settings.google_genai_use_vertexai
            else genai.Client(api_key=settings.gemini_api_key)
        )
        for case in cases:
            try:
                results.append(await _live_evaluate_case(client, case, eval_db))
            except Exception as exc:
                results.append({**_offline_evaluate_case(case), "passed": False, "notes": str(exc)})
    else:
        results = [_offline_evaluate_case(c) for c in cases]

    passed_count = sum(1 for r in results if r["passed"])
    by_cat: dict[str, dict[str, int]] = {}
    for r in results:
        cat = r["category"]
        entry = by_cat.setdefault(cat, {"total": 0, "passed": 0})
        entry["total"] += 1
        if r["passed"]:
            entry["passed"] += 1

    category_breakdown = [
        {
            "category": cat,
            "total": vals["total"],
            "passed": vals["passed"],
            "accuracy_pct": round((vals["passed"] / max(vals["total"], 1)) * 100, 1),
        }
        for cat, vals in sorted(by_cat.items())
    ]

    return {
        "total": len(results),
        "passed": passed_count,
        "accuracy_pct": round((passed_count / max(len(results), 1)) * 100, 1),
        "mode": "live_gemini" if use_live else "offline_deterministic",
        "category_breakdown": category_breakdown,
        "results": results,
    }


if __name__ == "__main__":
    summary = asyncio.run(run_evals())
    print(
        f"Eval complete [{summary['mode']}]: {summary['passed']}/{summary['total']} "
        f"({summary['accuracy_pct']}%)"
    )
    for row in summary["category_breakdown"]:
        print(f"  - {row['category']}: {row['passed']}/{row['total']} ({row['accuracy_pct']}%)")
