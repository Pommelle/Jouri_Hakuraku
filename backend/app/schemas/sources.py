from typing import Any, Literal
from pydantic import BaseModel, Field, SecretStr

SourceKind = Literal[
    "social_feed",
    "gis_sensor",
    "market_l2",
    "url",
    "rss",
    "api",
    "file",
    "webhook",
    "script",
]
ContentType = Literal["text", "image", "audio", "video", "geo", "table", "json", "binary"]


class SourceConfigIn(BaseModel):
    source_id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1)
    kind: SourceKind
    endpoint: str | None = None
    payload: str | None = None
    method: Literal["GET", "POST"] = "GET"
    headers: dict[str, str] = Field(default_factory=dict)
    api_key: SecretStr | None = None
    parser: str | None = None
    enabled: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class SourceStatus(BaseModel):
    source_id: str
    name: str
    kind: SourceKind
    enabled: bool
    configured: bool
    probe_status: str = "unknown"
    message: str | None = None


class SourceProbeRequest(BaseModel):
    config: SourceConfigIn


class RawObservation(BaseModel):
    observation_id: str
    source_id: str
    source_kind: SourceKind
    captured_at: str
    observed_at: str | None = None
    title: str | None = None
    content: str | None = None
    raw_payload_ref: str | None = None
    content_type: ContentType = "text"
    language: str | None = None
    location: dict[str, Any] | None = None
    entities: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    parse_confidence: float = Field(default=0.5, ge=0, le=1)
    needs_review: bool = False


class SourceProbeResult(BaseModel):
    ok: bool
    source: SourceStatus
    observations: list[RawObservation] = Field(default_factory=list)
    message: str
