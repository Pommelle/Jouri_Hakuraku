import json
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.model_gateway import model_gateway
from app.services.source_service import source_service


@pytest.fixture
def client():
    saved_providers = dict(model_gateway.providers)
    saved_sources = dict(source_service.sources)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        model_gateway.providers = saved_providers
        source_service.sources = saved_sources


def parse_sse_frames(raw_text: str) -> list[dict]:
    frames = []
    for block in raw_text.strip().split("\n\n"):
        lines = [line for line in block.splitlines() if line and not line.startswith(":")]
        if not lines:
            continue
        frame: dict[str, str] = {}
        for line in lines:
            if ":" in line:
                k, v = line.split(":", 1)
                frame[k.strip()] = v.strip()
        if "data" in frame:
            frames.append(
                {
                    "id": frame.get("id"),
                    "event": frame.get("event"),
                    "envelope": json.loads(frame["data"]),
                }
            )
    return frames


def test_smoke_health_and_provider_secret_isolation(client: TestClient):
    for path in ("/health", "/api/health"):
        res = client.get(path)
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"

    for role in ("worker", "master"):
        cfg = {
            "provider_id": f"smoke-{role}",
            "endpoint": f"mock://{role}",
            "model_name": f"mock-{role}-v1",
            "role": role,
            "api_key": "sk-top-secret-do-not-leak",
            "timeout_seconds": 30,
            "enabled": True,
        }
        probe = client.post("/api/providers/test", json={"config": cfg})
        assert probe.status_code == 200
        assert probe.json()["ok"] is True

        save = client.post("/api/providers", json=cfg)
        assert save.status_code == 200

    listing = client.get("/api/providers")
    assert listing.status_code == 200
    raw_dump = json.dumps(listing.json())
    assert "sk-top-secret-do-not-leak" not in raw_dump
    items = {item["provider_id"]: item for item in listing.json()["items"]}
    assert items["smoke-worker"]["configured"] is True
    assert items["smoke-master"]["configured"] is True


def test_smoke_full_e2e_three_channels_hitl_sse_and_imminent_strike(client: TestClient):
    # 0. Configure mock providers so debate completes deterministically without external network calls
    for role in ("worker", "master"):
        client.post(
            "/api/providers",
            json={
                "provider_id": f"kobe-{role}",
                "endpoint": f"mock://{role}",
                "model_name": f"mock-{role}",
                "role": role,
                "api_key": "mock-key",
                "timeout_seconds": 15,
                "enabled": True,
            },
        )
    source_service.sources.clear()

    # 1. Register all 3 dedicated custom source channels
    channels = [
        {
            "source_id": "smoke-social",
            "name": "Discord/X 聚合流",
            "kind": "social_feed",
            "payload": json.dumps(
                [
                    {
                        "post_id": "x-1892341",
                        "platform": "x_feed",
                        "author_tier": "osint_verified",
                        "timestamp": "2026-11-13T14:20:00Z",
                        "text": "多方信源交叉确认专项资金与执行团队已完成归集",
                        "independent_confirmations": 4,
                        "media_attached": True,
                        "indicator_id": "stk-01",
                    }
                ]
            ),
        },
        {
            "source_id": "smoke-gis",
            "name": "波斯湾 ADS-B 围栏",
            "kind": "gis_sensor",
            "payload": json.dumps(
                [
                    {
                        "aoi_id": "aoi-hormuz-north",
                        "aoi_name": "波斯湾北部巡逻空域",
                        "sensor_type": "adsb",
                        "timestamp": "2026-11-13T15:00:00Z",
                        "current_count": 0,
                        "baseline_14d_avg": 16.5,
                        "anomaly_type": "drop_to_zero",
                        "indicator_id": "trg-01",
                    }
                ]
            ),
        },
        {
            "source_id": "smoke-l2",
            "name": "原油 L2 异动流",
            "kind": "market_l2",
            "payload": json.dumps(
                [
                    {
                        "symbol": "BRENT-DEC26",
                        "venue": "ICE_L2",
                        "timestamp": "2026-11-13T15:10:00Z",
                        "metric": "bid_depth_drop_pct",
                        "current_value": -68.4,
                        "z_score": 3.8,
                        "spread_bps": 42.0,
                        "indicator_id": "trg-03",
                    }
                ]
            ),
        },
    ]

    for ch in channels:
        probe = client.post("/api/sources/probe", json={"config": ch})
        assert probe.status_code == 200
        assert probe.json()["ok"] is True
        assert len(probe.json()["observations"]) == 1
        saved = client.post("/api/sources", json=ch)
        assert saved.status_code == 200
        assert saved.json()["configured"] is True

    # 2. Start investigation (Stage 1: Planner -> HITL)
    start_res = client.post(
        "/api/investigations/start",
        json={
            "hypothesis": "评估某头部新能源车企未来 14 天内宣布债务重组或重大融资交割的可能性",
            "window_days": 14,
            "source_ids": ["smoke-social", "smoke-gis", "smoke-l2"],
        },
    )
    assert start_res.status_code == 200
    tid = start_res.json()["thread_id"]

    state_hitl = client.get(f"/api/investigations/{tid}/state").json()
    assert state_hitl["stage"] == "hitl"
    tree = state_hitl["tree"]
    assert len(tree["indicators"]) >= 8
    assert all("航母" not in ind["title"] and "轰炸机" not in ind["title"] for ind in tree["indicators"])

    # 3. Analyst edits tree: add a custom indicator & bind an unconfigured external sensor to test gap tracking
    tree["indicators"].append(
        {
            "id": "cus-9001",
            "title": "使领馆非必要人员撤离令",
            "description": "外交人员紧急撤离",
            "dimension": "外交",
            "modality": "HARD_CONSUMABLE_TRIGGER",
            "selected": True,
            "days_active": 1,
            "source_ids": ["unconfigured_diplomatic_wire"],
        }
    )

    # 4. Approve tree -> triggers Collector + Tagger + Red/Blue Debate + Purple Arbiter
    approve_res = client.post(f"/api/investigations/{tid}/approve-tree", json=tree)
    assert approve_res.status_code == 200

    # Duplicate approval must be rejected with 409
    dup_res = client.post(f"/api/investigations/{tid}/approve-tree", json=tree)
    assert dup_res.status_code == 409

    # 5. Verify final state, evidence mapping, intelligence gaps, debate & Rule A verdict
    final_state = client.get(f"/api/investigations/{tid}/state").json()
    assert final_state["stage"] == "report"
    assert "unconfigured_diplomatic_wire" in final_state["intelligence_gaps"]

    ev_by_ind = {e["indicator_id"]: e for e in final_state["evidence"]}
    assert ev_by_ind["stk-01"]["reliability"] == "B"
    assert ev_by_ind["stk-01"]["accuracy"] == 2
    assert ev_by_ind["trg-01"]["reliability"] == "A"
    assert ev_by_ind["trg-01"]["silence_flip"] is True
    assert ev_by_ind["trg-03"]["reliability"] == "A"
    assert ev_by_ind["trg-03"]["accuracy"] == 1

    assert len(final_state["debate"]) >= 4
    teams = {m["team"] for m in final_state["debate"]}
    assert teams == {"RED", "BLUE"}

    report = final_state["report"]
    assert report["verdict"] == "IMMINENT_STRIKE"
    assert report["stock_ratio"] == 1.0
    assert report["trigger_count"] >= 2
    assert report["brake_count"] == 0
    assert report["fatigue"] is True  # mil-01 has days_active=23 >= 21
    assert "IMMINENT_STRIKE" in report["markdown"]

    # 6. Verify SSE stream replay order & envelope contract for frontend
    sse_res = client.get(f"/api/investigations/{tid}/stream")
    assert sse_res.status_code == 200
    frames = parse_sse_frames(sse_res.text)
    event_names = [f["event"] for f in frames]
    assert event_names[0] == "planner.started"
    assert event_names[1] == "planner.completed"
    assert "collector.started" in event_names
    assert "collector.completed" in event_names
    assert event_names.count("debate.message") >= 4
    assert event_names[-1] == "arbiter.completed"

    # Verify envelope payload keys match frontend InvestigationWorkspace.tsx expectations
    planner_frame = next(f for f in frames if f["event"] == "planner.completed")
    assert "tree" in planner_frame["envelope"]["data"]
    arbiter_frame = frames[-1]
    assert arbiter_frame["envelope"]["data"]["verdict"] == "IMMINENT_STRIKE"

    # Verify incremental replay via last_event_id
    mid_id = frames[2]["id"]
    inc_res = client.get(f"/api/investigations/{tid}/stream?last_event_id={mid_id}")
    inc_frames = parse_sse_frames(inc_res.text)
    assert len(inc_frames) == len(frames) - 3
    assert inc_frames[-1]["event"] == "arbiter.completed"


def test_smoke_peace_hard_brake_veto_end_to_end(client: TestClient):
    for role in ("worker", "master"):
        client.post(
            "/api/providers",
            json={
                "provider_id": f"kobe-{role}",
                "endpoint": f"mock://{role}",
                "model_name": f"mock-{role}",
                "role": role,
                "timeout_seconds": 15,
                "enabled": True,
            },
        )
    source_service.sources.clear()
    client.post(
        "/api/sources",
        json={
            "source_id": "brake-feed",
            "name": "船坞大修卫星确认",
            "kind": "gis_sensor",
            "payload": json.dumps(
                [
                    {
                        "aoi_id": "aoi-drydock",
                        "aoi_name": "本土干船坞",
                        "sensor_type": "sar",
                        "current_count": 1,
                        "baseline_14d_avg": 0,
                        "summary": "前置法定监管审批被正式驳回",
                        "indicator_id": "blk-01",
                    }
                ]
            ),
        },
    )
    tid = client.post(
        "/api/investigations/start",
        json={"hypothesis": "验证某科技并购案中监管否决硬约束的一票否决链路", "window_days": 30},
    ).json()["thread_id"]
    tree = client.get(f"/api/investigations/{tid}/state").json()["tree"]
    client.post(f"/api/investigations/{tid}/approve-tree", json=tree)
    final_state = client.get(f"/api/investigations/{tid}/state").json()
    assert final_state["report"]["brake_count"] == 1
    assert final_state["report"]["verdict"] == "ROUTINE_FRICTION"

    # Completed investigation cannot be retried
    retry_done = client.post(f"/api/investigations/{tid}/retry")
    assert retry_done.status_code == 409


def test_smoke_failed_workflow_retry_recovery(client: TestClient):
    from app.workflow.graph import runtime

    for role in ("worker", "master"):
        client.post(
            "/api/providers",
            json={
                "provider_id": f"kobe-{role}",
                "endpoint": f"mock://{role}",
                "model_name": f"mock-{role}",
                "role": role,
                "timeout_seconds": 15,
                "enabled": True,
            },
        )
    tid = client.post(
        "/api/investigations/start",
        json={"hypothesis": "验证失败工作流的一键重试恢复机制", "window_days": 7},
    ).json()["thread_id"]

    # Simulate transient failure after tree generation
    runtime.states[tid]["stage"] = "failed"
    retry_res = client.post(f"/api/investigations/{tid}/retry")
    assert retry_res.status_code == 200
    assert retry_res.json()["status"] == "retry_started"

    recovered = client.get(f"/api/investigations/{tid}/state").json()
    assert recovered["stage"] == "report"
    assert recovered["report"]["verdict"] in {
        "IMMINENT_STRIKE",
        "COERCIVE_STACKING",
        "ROUTINE_FRICTION",
    }


def test_smoke_different_hypotheses_regenerate_distinct_trees(client: TestClient):
    for role in ("worker", "master"):
        client.post(
            "/api/providers",
            json={
                "provider_id": f"kobe-{role}",
                "endpoint": f"mock://{role}",
                "model_name": f"mock-{role}",
                "role": role,
                "timeout_seconds": 15,
                "enabled": True,
            },
        )
    t1 = client.post(
        "/api/investigations/start",
        json={"hypothesis": "评估某头部商业银行未来 30 天内下调存量房贷利率的概率", "window_days": 30},
    ).json()["thread_id"]
    t2 = client.post(
        "/api/investigations/start",
        json={"hypothesis": "判断某大模型厂商下周是否会发布新一代旗舰开源模型", "window_days": 7},
    ).json()["thread_id"]

    tree1 = client.get(f"/api/investigations/{t1}/state").json()["tree"]
    tree2 = client.get(f"/api/investigations/{t2}/state").json()["tree"]

    titles1 = [i["title"] for i in tree1["indicators"]]
    titles2 = [i["title"] for i in tree2["indicators"]]
    assert titles1 != titles2

    # Regenerating on the exact same hypothesis must also shift perspective
    t1_regen = client.post(
        "/api/investigations/start",
        json={
            "hypothesis": "评估某头部商业银行未来 30 天内下调存量房贷利率的概率",
            "window_days": 30,
            "regenerate": True,
        },
    ).json()["thread_id"]
    tree1_regen = client.get(f"/api/investigations/{t1_regen}/state").json()["tree"]
    titles1_regen = [i["title"] for i in tree1_regen["indicators"]]
    assert titles1_regen != titles1



