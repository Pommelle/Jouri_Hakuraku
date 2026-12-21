from __future__ import annotations
import json
import uuid
from datetime import datetime, timezone
import httpx
from app.schemas.sources import (
    RawObservation,
    SourceConfigIn,
    SourceProbeResult,
    SourceStatus,
)
from app.services.source_adapters import (
    parse_csv,
    parse_file,
    parse_gis_sensor,
    parse_json,
    parse_market_l2,
    parse_rss,
    parse_social_feed,
)


class SourceService:
    def __init__(self) -> None:
        self.sources: dict[str, SourceConfigIn] = {}

    def save(self, config: SourceConfigIn) -> SourceStatus:
        self.sources[config.source_id] = config
        return self.status(config)

    def status(self, c: SourceConfigIn) -> SourceStatus:
        return SourceStatus(
            source_id=c.source_id,
            name=c.name,
            kind=c.kind,
            enabled=c.enabled,
            configured=bool(c.endpoint or (c.payload and c.payload.strip())),
        )

    def list(self) -> list[SourceStatus]:
        return [self.status(c) for c in self.sources.values()]

    async def collect(self, source_id: str) -> list[RawObservation]:
        config = self.sources.get(source_id)
        if not config:
            return []
        result = await self.probe(config)
        return result.observations if result.ok else []

    async def collect_many(self, source_ids: list[str]) -> dict[str, list[RawObservation]]:
        target_ids = list(dict.fromkeys(list(source_ids) + list(self.sources.keys())))
        results = {}
        for source_id in target_ids:
            results[source_id] = await self.collect(source_id)
        return results

    async def probe(self, config: SourceConfigIn) -> SourceProbeResult:
        self.save(config)
        status = self.status(config)

        # Direct inline payload mode (ideal for social_feed, gis_sensor, market_l2)
        if config.payload and config.payload.strip():
            try:
                observations = self._parse(config, config.payload.strip(), "application/json")
                return SourceProbeResult(
                    ok=True,
                    source=status,
                    observations=observations,
                    message=f"已解析 {len(observations)} 条标准化观测记录",
                )
            except Exception as exc:
                return SourceProbeResult(
                    ok=False,
                    source=status,
                    message=f"数据格式解析失败: {exc}",
                )

        if config.kind == "file":
            try:
                observations = parse_file(config)
                return SourceProbeResult(
                    ok=True,
                    source=status,
                    observations=observations,
                    message=f"parsed {len(observations)} observations",
                )
            except Exception as exc:
                return SourceProbeResult(
                    ok=False, source=status, message=f"file adapter failed: {exc}"
                )

        if config.endpoint and config.endpoint.startswith("mock://"):
            obs = RawObservation(
                observation_id=str(uuid.uuid4()),
                source_id=config.source_id,
                source_kind=config.kind,
                captured_at=datetime.now(timezone.utc).isoformat(),
                title="Mock observation",
                content="mock source payload",
                metadata=config.metadata,
                parse_confidence=1.0,
            )
            return SourceProbeResult(
                ok=True,
                source=status,
                observations=[obs],
                message="mock source ready",
            )

        if not config.endpoint:
            return SourceProbeResult(
                ok=False,
                source=status,
                message="请填写数据接口 URL / 文件路径，或直接粘贴 JSON 数据",
            )

        try:
            headers = dict(config.headers)
            if config.api_key:
                headers["Authorization"] = f"Bearer {config.api_key.get_secret_value()}"
            async with httpx.AsyncClient(timeout=20) as client:
                r = await client.request(config.method, config.endpoint, headers=headers)
                r.raise_for_status()
            text = r.text[:50000]
            observations = self._parse(config, text, r.headers.get("content-type", ""))
            return SourceProbeResult(
                ok=True,
                source=status,
                observations=observations,
                message=f"parsed {len(observations)} observations",
            )
        except Exception as exc:
            return SourceProbeResult(ok=False, source=status, message=str(exc))

    def _parse(
        self, c: SourceConfigIn, text: str, content_type: str
    ) -> list[RawObservation]:
        if c.kind == "social_feed" or c.parser == "social_feed":
            return parse_social_feed(c, text)
        if c.kind == "gis_sensor" or c.parser == "gis_sensor":
            return parse_gis_sensor(c, text)
        if c.kind == "market_l2" or c.parser == "market_l2":
            return parse_market_l2(c, text)

        now = datetime.now(timezone.utc).isoformat()
        base = dict(
            source_id=c.source_id,
            source_kind=c.kind,
            captured_at=now,
            parse_confidence=0.65,
            needs_review=False,
        )
        if c.kind == "rss" or "xml" in content_type:
            try:
                return parse_rss(c, text)
            except Exception:
                pass
        if c.kind == "api" or "json" in content_type:
            try:
                return parse_json(c, text)
            except json.JSONDecodeError:
                pass
        if c.parser == "csv":
            return parse_csv(c, text)
        return [
            RawObservation(
                observation_id=str(uuid.uuid4()),
                title=c.name,
                content=text,
                metadata={"content_type": content_type},
                **base,
            )
        ]


source_service = SourceService()
