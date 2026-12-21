from app.schemas.report import DebateMessage


def argue(evidence) -> list[DebateMessage]:
    stock_ev = [e for e in evidence if e.modality.value == "HARD_STOCK_SHOW"]
    trigger_ev = [
        e
        for e in evidence
        if e.modality.value == "HARD_CONSUMABLE_TRIGGER" or e.silence_flip
    ]
    brake_ev = [e for e in evidence if e.modality.value == "PEACE_HARD_BRAKE"]
    soft_ev = [e for e in evidence if e.modality.value == "NARRATIVE_SOFT"]

    round1_ids = [e.id for e in (stock_ev[:2] + soft_ev[:1])] or (
        [evidence[0].id] if evidence else []
    )
    round2_ids = [e.id for e in (brake_ev[:1] + trigger_ev[:1])] or round1_ids

    stock_names = "、".join(f"「{e.title}」" for e in stock_ev[:2]) or "现有前置准备"

    if brake_ev:
        r2_text = f"当前存在明确的刚性阻断约束（「{brake_ev[0].title}」），在硬性门槛解除前，事件不具备短期落地的客观条件。"
    elif len(trigger_ev) < 2:
        r2_text = "目前的临界触发信号仍属孤立单点，缺乏第二个独立不可逆动作交叉印证，过早判定落地存在较高误报风险。"
    else:
        r2_text = "尽管出现多项异动，仍需核查是否存在统计噪音或阶段性测试干扰，建议紧盯未来 48 小时关键验证节点。"

    return [
        DebateMessage(
            team="BLUE",
            round=1,
            text=f"{stock_names}属于可逆的常规备选筹码或防御性配置，具备前置条件不等于必然触发最终决策。",
            evidence_ids=round1_ids,
        ),
        DebateMessage(
            team="BLUE",
            round=2,
            text=r2_text,
            evidence_ids=round2_ids,
        ),
    ]
