"""Built-in source adapters for normalized RawObservation envelopes."""
import csv
import io
import json
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.schemas.sources import ContentType, RawObservation, SourceConfigIn


def _observation(
    config: SourceConfigIn,
    *,
    title: str | None,
    content: str,
    observed_at: str | None = None,
    content_type: ContentType = "text",
    location: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
    parse_confidence: float = 0.85,
    needs_review: bool = False,
) -> RawObservation:
    return RawObservation(
        observation_id=str(uuid.uuid4()),
        source_id=config.source_id,
        source_kind=config.kind,
        captured_at=datetime.now(timezone.utc).isoformat(),
        observed_at=observed_at,
        title=title,
        content=content,
        content_type=content_type,
        location=location,
        metadata=metadata or {},
        parse_confidence=parse_confidence,
        needs_review=needs_review,
    )


def _extract_items(text: str) -> list[dict[str, Any]]:
    data = json.loads(text)
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        items = data.get("items", [data])
        return [x for x in items if isinstance(x, dict)]
    return []


def parse_social_feed(config: SourceConfigIn, text: str) -> list[RawObservation]:
    """Channel 1: Discord / X / Telegram pre-cleaned social intelligence feed."""
    items = _extract_items(text)
    tier_map = {
        "official": "B",
        "osint_verified": "B",
        "eyewitness": "C",
        "unverified": "D",
    }
    out: list[RawObservation] = []
    for item in items[:100]:
        platform = str(item.get("platform") or "social").upper()
        author_tier = str(item.get("author_tier") or "eyewitness").lower()
        confirmations = int(item.get("independent_confirmations") or 1)
        media = bool(item.get("media_attached", False))
        reliability = tier_map.get(author_tier, "C")
        if confirmations >= 3 and media:
            accuracy = 2
        elif confirmations >= 2:
            accuracy = 3
        else:
            accuracy = 4

        confidence = min(0.95, 0.60 + 0.08 * min(confirmations, 4) + (0.05 if media else 0.0))
        body = str(item.get("text") or item.get("summary") or "")
        title = item.get("title") or f"[{platform}] {body[:36]}…" if len(body) > 36 else f"[{platform}] {body}"
        out.append(
            _observation(
                config,
                title=title,
                content=body,
                observed_at=item.get("timestamp"),
                content_type="text",
                parse_confidence=round(confidence, 2),
                needs_review=accuracy >= 4,
                metadata={
                    "adapter": "social_feed",
                    "post_id": item.get("post_id"),
                    "platform": item.get("platform", "social"),
                    "author_tier": author_tier,
                    "independent_confirmations": confirmations,
                    "media_attached": media,
                    "reliability": reliability,
                    "accuracy": accuracy,
                    "silence_flip": bool(item.get("silence_flip", False)),
                    "indicator_id": item.get("indicator_id"),
                },
            )
        )
    return out


def parse_gis_sensor(config: SourceConfigIn, text: str) -> list[RawObservation]:
    """Channel 2: GIS Geofence / ADS-B / AIS / SAR spatial anomaly feed."""
    items = _extract_items(text)
    out: list[RawObservation] = []
    for item in items[:100]:
        aoi_id = str(item.get("aoi_id") or "aoi-unknown")
        aoi_name = str(item.get("aoi_name") or aoi_id)
        sensor_type = str(item.get("sensor_type") or "adsb").lower()
        current_count = float(item.get("current_count", 0))
        baseline_avg = float(item.get("baseline_14d_avg", 0))
        anomaly_type = str(item.get("anomaly_type") or "").lower()

        silence_flip = bool(
            item.get("silence_flip")
            or anomaly_type == "drop_to_zero"
            or (current_count == 0 and baseline_avg >= 5)
        )
        reliability = "A" if sensor_type in {"adsb", "ais", "sar", "notam"} else "B"
        accuracy = 1 if sensor_type in {"sar", "notam"} else 2

        summary = str(
            item.get("summary")
            or f"{aoi_name} ({sensor_type.upper()}) 当前目标数 {current_count:g}，14天基线均值 {baseline_avg:g}"
        )
        title = item.get("title") or f"[{sensor_type.upper()}] {aoi_name} · {'静默归零' if silence_flip else '态势快照'}"
        out.append(
            _observation(
                config,
                title=title,
                content=summary,
                observed_at=item.get("timestamp"),
                content_type="geo",
                location={"aoi_id": aoi_id, "aoi_name": aoi_name},
                parse_confidence=0.94,
                needs_review=False,
                metadata={
                    "adapter": "gis_sensor",
                    "aoi_id": aoi_id,
                    "aoi_name": aoi_name,
                    "sensor_type": sensor_type,
                    "current_count": current_count,
                    "baseline_14d_avg": baseline_avg,
                    "anomaly_type": anomaly_type or ("drop_to_zero" if silence_flip else "normal"),
                    "reliability": reliability,
                    "accuracy": accuracy,
                    "silence_flip": silence_flip,
                    "indicator_id": item.get("indicator_id"),
                },
            )
        )
    return out


def parse_market_l2(config: SourceConfigIn, text: str) -> list[RawObservation]:
    """Channel 3: Financial Market L2 orderbook / prediction market anomaly feed."""
    items = _extract_items(text)
    out: list[RawObservation] = []
    for item in items[:100]:
        symbol = str(item.get("symbol") or "UNKNOWN")
        venue = str(item.get("venue") or "L2")
        metric = str(item.get("metric") or "depth_anomaly")
        current_value = float(item.get("current_value", 0.0))
        z_score = float(item.get("z_score", 0.0))
        spread_bps = float(item.get("spread_bps", 0.0))

        is_extreme = abs(z_score) >= 3.0
        summary = str(
            item.get("summary")
            or f"{symbol} ({venue}) {metric}={current_value:g}, Z-Score={z_score:g}σ, 价差 {spread_bps:g} bps"
        )
        title = item.get("title") or f"[{venue}] {symbol} · {metric} ({z_score:+.1f}σ)"
        out.append(
            _observation(
                config,
                title=title,
                content=summary,
                observed_at=item.get("timestamp"),
                content_type="table",
                parse_confidence=0.96,
                needs_review=not is_extreme,
                metadata={
                    "adapter": "market_l2",
                    "symbol": symbol,
                    "venue": venue,
                    "metric": metric,
                    "current_value": current_value,
                    "z_score": z_score,
                    "spread_bps": spread_bps,
                    "reliability": "A",
                    "accuracy": 1 if is_extreme else 2,
                    "silence_flip": False,
                    "indicator_id": item.get("indicator_id"),
                },
            )
        )
    return out


def parse_json(config: SourceConfigIn, text: str) -> list[RawObservation]:
    data = json.loads(text)
    items = (
        data
        if isinstance(data, list)
        else data.get("items", [data])
        if isinstance(data, dict)
        else [data]
    )
    return [
        _observation(
            config,
            title=item.get("title") if isinstance(item, dict) else "observation",
            content=json.dumps(item, ensure_ascii=False)
            if isinstance(item, (dict, list))
            else str(item),
            metadata={"adapter": "json"},
        )
        for item in items[:100]
    ]


def parse_csv(config: SourceConfigIn, text: str) -> list[RawObservation]:
    rows = list(csv.DictReader(io.StringIO(text)))
    return [
        _observation(
            config,
            title=row.get("title"),
            content=json.dumps(row, ensure_ascii=False),
            metadata={"adapter": "csv"},
        )
        for row in rows[:100]
    ]


def parse_rss(config: SourceConfigIn, text: str) -> list[RawObservation]:
    root = ET.fromstring(text)
    items = []
    for node in root.findall(".//item") + root.findall(
        ".//{http://www.w3.org/2005/Atom}entry"
    ):
        title = (
            node.findtext("title")
            or node.findtext("{http://www.w3.org/2005/Atom}title")
            or "RSS item"
        )
        description = (
            node.findtext("description")
            or node.findtext("{http://www.w3.org/2005/Atom}summary")
            or node.findtext("{http://www.w3.org/2005/Atom}content")
            or ""
        )
        items.append(
            _observation(config, title=title, content=description, metadata={"adapter": "rss"})
        )
    return items[:100]


def parse_file(config: SourceConfigIn) -> list[RawObservation]:
    if not config.endpoint:
        return []
    path = Path(config.endpoint)
    text = path.read_text(encoding="utf-8")
    if config.parser == "csv" or path.suffix.lower() == ".csv":
        return parse_csv(config, text)
    if path.suffix.lower() in {".json", ".jsonl"}:
        return parse_json(config, text)
    return [_observation(config, title=path.name, content=text, metadata={"adapter": "file"})]
