from app.schemas.report import DebateMessage


def argue(evidence) -> list[DebateMessage]:
    stock_ev = [e for e in evidence if e.modality.value == "HARD_STOCK_SHOW"]
    trigger_ev = [
        e
        for e in evidence
        if e.modality.value == "HARD_CONSUMABLE_TRIGGER" or e.silence_flip
    ]
    stock_ids = [e.id for e in stock_ev[:2]] or ([evidence[0].id] if evidence else [])
    trigger_ids = [e.id for e in trigger_ev[:2]] or stock_ids

    stock_names = "、".join(f"「{e.title}」" for e in stock_ev[:2]) or "多项前置筹备"
    trigger_names = "、".join(f"「{e.title}」" for e in trigger_ev[:2]) or "临界异动信号"

    return [
        DebateMessage(
            team="RED",
            round=1,
            text=f"前置条件已完成实质性铺垫（如{stock_names}），持续时间越长越容易引发外界常态化麻痹，不能因尚未官宣就低估基础势能。",
            evidence_ids=stock_ids,
        ),
        DebateMessage(
            team="RED",
            round=2,
            text=f"关键临界信号{trigger_names}已浮现，这类高沉没成本或反常静默信号难以伪造，不能用低成本的口头维稳表态去对冲硬异动。",
            evidence_ids=trigger_ids,
        ),
    ]
