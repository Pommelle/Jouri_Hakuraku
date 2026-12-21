import asyncio, uuid, json
from collections import defaultdict
from app.agents.planner import generate_indicator_tree
from app.agents.collector_tagger import collect
from app.agents.red_team import argue as red_argue
from app.agents.blue_team import argue as blue_argue
from app.agents.purple_arbiter import adjudicate
from app.schemas.indicator_tree import IndicatorTree
from app.schemas.common import EventEnvelope
from app.schemas.report import DebateMessage
from app.services.persistence import checkpoint_store, event_bus
from app.services.model_gateway import model_gateway
from app.services.source_service import source_service


class Runtime:
    def __init__(self):
        self.states: dict[str, dict] = {}
        self.subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self.events: dict[str, list[dict]] = defaultdict(list)

    def subscribe_queue(self, tid: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self.subscribers[tid].add(q)
        return q

    def unsubscribe_queue(self, tid: str, q: asyncio.Queue) -> None:
        self.subscribers[tid].discard(q)

    async def emit(self, tid: str, event: str, stage: str, data: dict):
        item = EventEnvelope(
            event_id=str(uuid.uuid4()),
            thread_id=tid,
            event=event,
            stage=stage,
            data=data,
        ).model_dump(mode="json")
        self.events[tid].append(item)
        for q in list(self.subscribers[tid]):
            await q.put(item)
        await checkpoint_store.save_event(item)
        await event_bus.publish(tid, item)

    async def persist(self, tid: str):
        await checkpoint_store.save_state(tid, self.states[tid])

    async def ai_debate(self, evidence):
        prompt = [
            {
                "role": "system",
                "content": "你是跨领域开源情报与风险研判的红蓝对抗主持人（议题涵盖宏观金融、商业、政策、科技或地缘等，请严格紧扣给定证据内容辩论，切勿套用无关的军事话术）。只返回 JSON，格式为 {messages:[{team:RED|BLUE,round:1|2,text:string,evidence_ids:string[]}] }。红方负责论证事件即将突破临界点并挑战麻痹偏见，蓝方负责论证现有信号仍属可逆筹码或存在阻断约束。每条核心论点必须引用已有 evidence ID。",
            },
            {
                "role": "user",
                "content": json.dumps([e.model_dump() for e in evidence], ensure_ascii=False),
            },
        ]
        schema = {
            "type": "object",
            "properties": {
                "messages": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "team": {"type": "string", "enum": ["RED", "BLUE"]},
                            "round": {"type": "integer", "enum": [1, 2]},
                            "text": {"type": "string"},
                            "evidence_ids": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["team", "round", "text", "evidence_ids"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["messages"],
            "additionalProperties": False,
        }
        try:
            result = await model_gateway.complete("master", prompt, schema)
            parsed = [
                DebateMessage.model_validate(item)
                for item in result.get("structured", {}).get("messages", [])
            ]
            if parsed:
                return parsed
        except Exception:
            pass
        return red_argue(evidence) + blue_argue(evidence)

    async def start(
        self, tid: str, hypothesis: str, window_days: int, regenerate: bool = False
    ):
        try:
            self.states[tid]["stage"] = "planner"
            await self.persist(tid)
            await self.emit(
                tid,
                "planner.started",
                "planner",
                {"hypothesis": hypothesis, "regenerate": regenerate},
            )
            tree = await generate_indicator_tree(
                hypothesis, window_days, regenerate=regenerate
            )
            self.states[tid].update({"stage": "hitl", "tree": tree.model_dump()})
            await self.persist(tid)
            await self.emit(tid, "planner.completed", "hitl", {"tree": tree.model_dump()})
        except Exception as exc:
            self.states[tid].update(
                {
                    "stage": "failed",
                    "errors": [
                        {
                            "code": "PLANNER_FAILED",
                            "message": str(exc),
                            "retryable": False,
                            "stage": "planner",
                        }
                    ],
                }
            )
            await self.persist(tid)
            await self.emit(tid, "workflow.failed", "planner", self.states[tid]["errors"][0])

    async def approve(self, tid: str, tree_data: dict):
        try:
            tree = IndicatorTree.model_validate(tree_data)
            self.states[tid].update({"stage": "collector", "tree": tree.model_dump()})
            await self.persist(tid)
            await self.emit(tid, "collector.started", "collector", {})
            await asyncio.sleep(0.01)
            source_ids = [
                source_id
                for indicator in tree.indicators
                if indicator.selected
                for source_id in indicator.source_ids
            ]
            observations = await source_service.collect_many(source_ids)
            evidence = collect(tree, observations)
            self.states[tid].update(
                {
                    "stage": "debate",
                    "evidence": [e.model_dump() for e in evidence],
                    "intelligence_gaps": [
                        source_id for source_id in dict.fromkeys(source_ids) if not observations.get(source_id)
                    ],
                }
            )
            await self.persist(tid)
            await self.emit(
                tid,
                "collector.completed",
                "debate",
                {
                    "evidence": self.states[tid]["evidence"],
                    "intelligence_gaps": self.states[tid].get("intelligence_gaps", []),
                },
            )
            debate = await self.ai_debate(evidence)
            self.states[tid]["debate"] = []
            for message in debate:
                self.states[tid]["debate"].append(message.model_dump())
                await self.persist(tid)
                await self.emit(tid, "debate.message", "debate", message.model_dump())
            selected_stock = sum(
                i.selected and i.modality.value == "HARD_STOCK_SHOW" for i in tree.indicators
            )
            report = adjudicate(
                evidence, debate, selected_stock_count=selected_stock, tree=tree
            )
            self.states[tid].update({"stage": "report", "report": report.model_dump()})
            await self.persist(tid)
            await self.emit(tid, "arbiter.completed", "report", report.model_dump())
        except Exception as exc:
            self.states[tid].update(
                {
                    "stage": "failed",
                    "errors": [
                        {
                            "code": "WORKFLOW_FAILED",
                            "message": str(exc),
                            "retryable": True,
                            "stage": self.states[tid].get("stage", "unknown"),
                        }
                    ],
                }
            )
            await self.persist(tid)
            await self.emit(
                tid, "workflow.failed", self.states[tid]["stage"], self.states[tid]["errors"][0]
            )


runtime = Runtime()
