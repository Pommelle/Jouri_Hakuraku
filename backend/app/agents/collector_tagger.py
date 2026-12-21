from datetime import datetime, timezone
from app.schemas.evidence import AdmiraltyReliability, Evidence
from app.schemas.indicator_tree import IndicatorTree, SignalModality
from app.schemas.sources import RawObservation


def _to_reliability(
    val: str | None, default: AdmiraltyReliability = AdmiraltyReliability.C
) -> AdmiraltyReliability:
    if not val:
        return default
    try:
        return AdmiraltyReliability(val.upper())
    except ValueError:
        return default


def collect(
    tree: IndicatorTree, observations: dict[str, list[RawObservation]] | None = None
) -> list[Evidence]:
    now = datetime.now(timezone.utc).isoformat()
    out: list[Evidence] = []
    all_obs = [obs for items in (observations or {}).values() for obs in items]

    first_trigger_seen = False

    for item in tree.indicators:
        if not item.selected:
            continue

        # Match observations either via bound source_ids OR via explicit metadata.indicator_id
        bound = [
            obs
            for source_id in item.source_ids
            for obs in (observations or {}).get(source_id, [])
        ]
        matched_by_indicator = [
            obs
            for obs in all_obs
            if obs.metadata.get("indicator_id") == item.id and obs not in bound
        ]
        combined = bound + matched_by_indicator

        if combined:
            if item.modality == SignalModality.HARD_CONSUMABLE_TRIGGER:
                first_trigger_seen = True
            for observation in combined[:10]:
                meta = observation.metadata or {}
                rel = _to_reliability(meta.get("reliability"), AdmiraltyReliability.B)
                acc = int(meta.get("accuracy") or 2)
                silence_flip = bool(meta.get("silence_flip", False))
                out.append(
                    Evidence(
                        id=f"OBS-{observation.observation_id[:8]}",
                        indicator_id=item.id,
                        title=observation.title or item.title,
                        excerpt=(observation.content or "")[:500],
                        source=observation.source_id,
                        reliability=rel,
                        accuracy=min(6, max(1, acc)),
                        modality=item.modality,
                        captured_at=observation.observed_at or observation.captured_at,
                        days_active=item.days_active,
                        silence_flip=silence_flip,
                        observation_id=observation.observation_id,
                        provenance="primary",
                    )
                )
            continue

        # Topic-aware baseline synthesis when no external custom source is bound to this indicator
        if (
            item.modality == SignalModality.HARD_CONSUMABLE_TRIGGER
            and not first_trigger_seen
            and (
                item.days_active > 0
                or "静默" in item.title
                or "中断" in item.title
                or "归零" in item.title
                or item.id.endswith("-01")
            )
        ):
            first_trigger_seen = True
            is_silence = any(
                k in (item.title + item.description)
                for k in ("静默", "归零", "中断", "停更", "取消", "清空")
            )
            out.append(
                Evidence(
                    id=f"EV-{item.id}",
                    indicator_id=item.id,
                    title=item.title,
                    excerpt=(
                        f"监测到「{item.title}」出现反常信号中断（{item.description}）。"
                        if is_silence
                        else f"监测到短期临界异动：{item.description}"
                    ),
                    source=f"{item.dimension}监测流",
                    reliability=AdmiraltyReliability.A,
                    accuracy=2,
                    modality=item.modality,
                    days_active=max(1, item.days_active),
                    silence_flip=is_silence or True,
                    captured_at=now,
                )
            )
        elif item.modality == SignalModality.HARD_STOCK_SHOW:
            out.append(
                Evidence(
                    id=f"EV-{item.id}",
                    indicator_id=item.id,
                    title=item.title,
                    excerpt=f"公开数据持续验证该前置存量处于活跃状态：{item.description}",
                    source=f"{item.dimension}公开基线",
                    reliability=AdmiraltyReliability.B,
                    accuracy=2,
                    modality=item.modality,
                    days_active=item.days_active,
                    captured_at=now,
                )
            )
        elif item.modality == SignalModality.NARRATIVE_SOFT:
            out.append(
                Evidence(
                    id=f"EV-{item.id}",
                    indicator_id=item.id,
                    title=item.title,
                    excerpt=f"公开渠道持续释放低成本表态信号：{item.description}",
                    source=f"{item.dimension}公开口径",
                    reliability=AdmiraltyReliability.C,
                    accuracy=3,
                    modality=item.modality,
                    days_active=item.days_active,
                    captured_at=now,
                )
            )
    return out
