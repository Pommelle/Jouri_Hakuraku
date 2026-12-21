import time, json
from typing import Any
import httpx
from app.config.settings import settings
from app.schemas.providers import ProviderConfigIn, ProviderProbeResult


class ModelGateway:
    def __init__(self):
        self.providers: dict[str, ProviderConfigIn] = {}

    def save(self, config: ProviderConfigIn):
        if (not config.api_key or not config.api_key.get_secret_value()) and not config.endpoint.startswith("mock://"):
            fallback_secret = self._resolve_secret(config)
            if fallback_secret:
                config = config.model_copy(update={"api_key": fallback_secret})
        for pid, existing in list(self.providers.items()):
            if existing.role == config.role and pid != config.provider_id:
                del self.providers[pid]
        self.providers[config.provider_id] = config

    def configure_defaults(
        self,
        endpoint: str,
        api_key,
        worker_model_name: str,
        master_model_name: str,
        timeout_seconds: int,
    ):
        if not endpoint:
            return
        if not endpoint.startswith("mock://") and not api_key:
            return
        self.save(
            ProviderConfigIn(
                provider_id="kobe-worker",
                endpoint=endpoint,
                model_name=worker_model_name,
                role="worker",
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                enabled=True,
            )
        )
        self.save(
            ProviderConfigIn(
                provider_id="kobe-master",
                endpoint=endpoint,
                model_name=master_model_name,
                role="master",
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                enabled=True,
            )
        )

    def statuses(self):
        return [
            {
                "provider_id": c.provider_id,
                "endpoint": c.endpoint,
                "model_name": c.model_name,
                "role": c.role,
                "enabled": c.enabled,
                "configured": bool(
                    (c.api_key and c.api_key.get_secret_value())
                    or c.api_key_ref
                    or c.endpoint.startswith("mock://")
                ),
                "probe_status": "unknown",
            }
            for c in self.providers.values()
        ]

    def _resolve_secret(self, config: ProviderConfigIn) -> str | None:
        if config.api_key and config.api_key.get_secret_value():
            return config.api_key.get_secret_value()
        existing = self.providers.get(config.provider_id)
        if not existing:
            existing = next((c for c in self.providers.values() if c.role == config.role), None)
        if existing and existing.api_key and existing.api_key.get_secret_value():
            return existing.api_key.get_secret_value()
        if settings.model_api_key and settings.model_api_key.get_secret_value():
            return settings.model_api_key.get_secret_value()
        return None

    async def probe(self, config: ProviderConfigIn) -> ProviderProbeResult:
        if config.endpoint.startswith("mock://"):
            return ProviderProbeResult(
                ok=True,
                provider_id=config.provider_id,
                role=config.role,
                model_name=config.model_name,
                latency_ms=1,
                message="mock provider ready",
            )
        secret = self._resolve_secret(config)
        headers = {"Authorization": f"Bearer {secret}"} if secret else {}
        start = time.perf_counter()
        probe_timeout = min(config.timeout_seconds, 12)
        try:
            async with httpx.AsyncClient(timeout=probe_timeout) as client:
                r = await client.get(config.endpoint.rstrip("/") + "/models", headers=headers)
                if r.status_code in (404, 405):
                    r = await client.post(
                        config.endpoint.rstrip("/") + "/chat/completions",
                        headers=headers,
                        json={
                            "model": config.model_name,
                            "messages": [{"role": "user", "content": "ping"}],
                            "max_tokens": 1,
                        },
                    )
                    r.raise_for_status()
                else:
                    r.raise_for_status()
                    payload = r.json()
                    available = [
                        m.get("id")
                        for m in (payload.get("data") or [])
                        if isinstance(m, dict) and m.get("id")
                    ]
                    if available and config.model_name not in available:
                        sample = ", ".join(available[:6])
                        return ProviderProbeResult(
                            ok=False,
                            provider_id=config.provider_id,
                            role=config.role,
                            model_name=config.model_name,
                            latency_ms=round((time.perf_counter() - start) * 1000),
                            message=f"端点已连通，但模型 '{config.model_name}' 不在可用列表中（当前可用如: {sample}）",
                        )
            return ProviderProbeResult(
                ok=True,
                provider_id=config.provider_id,
                role=config.role,
                model_name=config.model_name,
                latency_ms=round((time.perf_counter() - start) * 1000),
                message="endpoint & model verified",
            )
        except Exception as exc:
            return ProviderProbeResult(
                ok=False,
                provider_id=config.provider_id,
                role=config.role,
                model_name=config.model_name,
                latency_ms=round((time.perf_counter() - start) * 1000),
                message=str(exc),
            )

    async def complete(
        self,
        role: str,
        messages: list[dict[str, Any]],
        schema: dict | None = None,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        candidates = [c for c in self.providers.values() if c.role == role and c.enabled]
        if not candidates or candidates[0].endpoint.startswith("mock://"):
            return {"text": "mock completion", "role": role, "model": "mock", "structured": {}}
        c = candidates[0]
        secret = self._resolve_secret(c)
        headers = {"Authorization": f"Bearer {secret}"} if secret else {}
        payload: dict[str, Any] = {
            "model": c.model_name,
            "messages": messages,
            "temperature": temperature,
        }
        if schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "structured_output", "strict": True, "schema": schema},
            }
        url = c.endpoint.rstrip("/") + "/chat/completions"
        async with httpx.AsyncClient(timeout=c.timeout_seconds) as client:
            r = await client.post(url, headers=headers, json=payload)
            if r.status_code == 400 and schema:
                payload.pop("response_format", None)
                r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
        text = data["choices"][0]["message"]["content"]
        structured = {}
        if schema:
            try:
                normalized = text.strip().replace("<escape>", "").replace("</escape>", "")
                if "```" in normalized:
                    normalized = normalized.split("```", 1)[-1]
                    if normalized.startswith("json"):
                        normalized = normalized[4:]
                    normalized = normalized.rsplit("```", 1)[0].strip()
                parsed_json = json.loads(normalized)
                structured = (
                    {"indicators": parsed_json}
                    if isinstance(parsed_json, list)
                    else parsed_json
                )
            except json.JSONDecodeError:
                structured = {}
        return {"text": text, "role": role, "model": c.model_name, "structured": structured}


model_gateway = ModelGateway()
