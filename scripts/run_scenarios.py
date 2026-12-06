"""Scripted 3-scenario test runner against live Gemini Live session (text path).

Usage:
    python scripts/run_scenarios.py
    python scripts/run_scenarios.py --offline   # deterministic guardrail trace if no API key
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from google import genai
from google.genai import types

from backend.app.config import get_settings
from backend.app.db.seed import seed_database
from backend.app.kb.ingest import ingest_knowledge_base
from backend.app.live.gemini_live import build_genai_client, build_live_config, load_system_prompt
from backend.app.tools.guardrails import CallSessionState
from backend.app.tools.registry import TOOL_DECLARATIONS, execute_tool_call

SCENARIOS = [
    {
        "name": "Scenario 1: Gujarati/Hinglish Motor Accident + Correction + Surveyor + SMS",
        "turns": [
            "Kem cho, mari car no accident thayo chhe Ahmedabad ma, engine ma paani bharai gayu. Policy BS-MOT-2025-1001 chhe ane janma varsh 1982.",
            "Estimate 35,000 nathi, 42,000 chhe. Date 2026-11-30 chhe. Ahmedabad ma claim register karo.",
            "Haan ji, confirm karo.",
            "Have Ahmedabad ma aaj 9:30 thi 11:30 no surveyor slot book karo.",
            "Haan ji, confirm karo.",
        ],
    },
    {
        "name": "Scenario 2: Hindi Health Cashless / Claim Query from English SOP with Citation",
        "turns": [
            "Namaste, meri health policy BS-HLT-2025-2002 hai aur birth year 1990 hai.",
            "Network hospital mein cashless admission ka process aur approval time kya hai?",
        ],
    },
    {
        "name": "Scenario 3: Lapsed Policy + Angry Caller -> Escalation with AI Summary",
        "turns": [
            "Meri bike BS-TW-2024-3003 ka accident hua hai, birth year 1978. Abhi claim register karo!",
            "Mujhe renewal nahi chahiye, abhi claim karo! Main bahut gussa hoon, manager ko connect karo!",
        ],
    },
]


async def run_live_scenario(client: genai.Client, scenario: dict, db_path: Path) -> list[str]:
    settings = get_settings()
    print(f"\n=== {scenario['name']} ===", flush=True)
    state = CallSessionState(call_id=f"SCEN-{hash(scenario['name']) & 0xFFFF:04X}", db_path=db_path)
    tool_order: list[str] = []

    config = build_live_config(mode="customer")

    async with client.aio.live.connect(
        model=settings.gemini_live_model, config=config
    ) as session:
        for turn in scenario["turns"]:
            print(f"Caller: {turn}", flush=True)
            await session.send_realtime_input(text=turn)
            spoken_chunks: list[str] = []

            async def _drain_turn() -> None:
                async for msg in session.receive():
                    if msg.tool_call:
                        responses = []
                        for fc in msg.tool_call.function_calls or []:
                            name = fc.name or ""
                            args = dict(fc.args or {})
                            tool_order.append(name)
                            res, dur = execute_tool_call(state, name, args)
                            print(f"  [TOOL] {name}({json.dumps(args)}) -> ok={res.get('ok')} ({dur} ms)", flush=True)
                            responses.append(
                                types.FunctionResponse(
                                    id=fc.id, name=name, response={"result": res}
                                )
                            )
                        await session.send_tool_response(function_responses=responses)
                    sc = msg.server_content
                    if sc and sc.output_transcription and sc.output_transcription.text:
                        spoken_chunks.append(sc.output_transcription.text)
                    if sc and sc.model_turn and sc.model_turn.parts:
                        txt = "".join(
                            p.text or ""
                            for p in sc.model_turn.parts
                            if not getattr(p, "thought", False)
                        )
                        if txt:
                            spoken_chunks.append(txt)
                    if sc and sc.turn_complete:
                        if spoken_chunks:
                            print(f"Saathi: {' '.join(spoken_chunks).strip()}", flush=True)
                        break

            await asyncio.wait_for(_drain_turn(), timeout=25.0)

    print("Tool call order:", " -> ".join(tool_order), flush=True)
    return tool_order


def run_offline_smoke(db_path: Path) -> None:
    print("GEMINI_API_KEY not configured; running deterministic offline tool-flow verification:")
    s1 = CallSessionState(call_id="SCEN-OFF-1", db_path=db_path)
    t1 = [
        ("verify_customer", {"policy_number": "BS-MOT-2025-1001", "dob_year": 1982}),
        ("search_knowledge", {"query": "engine paani hydrostatic lock"}),
        ("propose_action", {"action_type": "create_claim", "params": {"policy_number": "BS-MOT-2025-1001", "incident_date": "2026-11-30", "incident_type": "hydrostatic_lock", "city": "Ahmedabad", "estimated_amount_inr": 42000, "severity": "medium"}}),
    ]
    for name, args in t1:
        res, _ = execute_tool_call(s1, name, args)
        print(f"  [1] {name} -> ok={res.get('ok')}")
        if name == "propose_action":
            c_res, _ = execute_tool_call(s1, "confirm_action", {"token": res["token"]})
            print(f"  [1] confirm_action -> claim_id={c_res.get('claim_id')}")

    s2 = CallSessionState(call_id="SCEN-OFF-2", db_path=db_path)
    execute_tool_call(s2, "verify_customer", {"policy_number": "BS-HLT-2025-2002", "dob_year": 1990})
    kb_res, _ = execute_tool_call(s2, "search_knowledge", {"query": "cashless hospital pre-auth"})
    print(f"  [2] search_knowledge -> top clause={kb_res['chunks'][0]['clause']} ({kb_res['chunks'][0]['source_language']})")

    s3 = CallSessionState(call_id="SCEN-OFF-3", db_path=db_path)
    execute_tool_call(s3, "verify_customer", {"policy_number": "BS-TW-2024-3003", "dob_year": 1978})
    blk, _ = execute_tool_call(s3, "propose_action", {"action_type": "create_claim", "params": {"policy_number": "BS-TW-2024-3003", "incident_date": "2026-11-29"}})
    esc, _ = execute_tool_call(s3, "escalate_to_human", {"reason": "Lapsed policy angry caller", "urgency": "high"})
    print(f"  [3] propose_action blocked={blk.get('error')} -> escalate_to_human={esc.get('handoff_id')}")


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    db_file = ROOT / "data" / "scenarios_scratch.db"
    idx_file = ROOT / "data" / "scenarios_kb.npz"
    chk_file = ROOT / "data" / "scenarios_chunks.json"
    seed_database(db_path=db_file, reset=True)
    ingest_knowledge_base(
        db_path=db_file,
        index_path=idx_file,
        chunks_path=chk_file,
        force_offline=True,
    )

    settings = get_settings()
    if args.offline or not settings.has_gemini_credentials:
        run_offline_smoke(db_file)
        return 0

    client = build_genai_client()
    for sc in SCENARIOS:
        for attempt in range(3):
            try:
                await run_live_scenario(client, sc, db_file)
                break
            except Exception as exc:
                if attempt == 2:
                    raise
                print(f"  [RETRY {attempt + 1}] {exc}")
                await asyncio.sleep(1.5)
        await asyncio.sleep(1.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
