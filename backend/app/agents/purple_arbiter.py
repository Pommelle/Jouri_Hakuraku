from app.schemas.indicator_tree import IndicatorTree
from app.schemas.report import Report, Verdict
from app.config.settings import settings

VERDICT_LABELS = {
    Verdict.IMMINENT_STRIKE: "临界触发 · 即将落地",
    Verdict.COERCIVE_STACKING: "条件蓄势 · 悬而未决",
    Verdict.ROUTINE_FRICTION: "常态波动 · 条件未满",
}


def _build_watchlist(evidence, tree: IndicatorTree | None) -> list[str]:
    if tree and tree.indicators:
        ev_ind_ids = {e.indicator_id for e in evidence}
        pending_triggers = [
            i.title
            for i in tree.indicators
            if i.selected
            and i.modality.value == "HARD_CONSUMABLE_TRIGGER"
            and i.id not in ev_ind_ids
        ]
        pending_brakes = [
            i.title
            for i in tree.indicators
            if i.selected
            and i.modality.value == "PEACE_HARD_BRAKE"
            and i.id not in ev_ind_ids
        ]
        active_triggers = [
            i.title
            for i in tree.indicators
            if i.selected
            and i.modality.value == "HARD_CONSUMABLE_TRIGGER"
            and i.id in ev_ind_ids
        ]
        merged = pending_triggers + pending_brakes + active_triggers
        if merged:
            return list(dict.fromkeys(merged))[:4]

    from_ev = [
        e.title
        for e in evidence
        if e.modality.value in ("HARD_CONSUMABLE_TRIGGER", "PEACE_HARD_BRAKE")
    ]
    if from_ev:
        return list(dict.fromkeys(from_ev))[:3]

    return [
        "第二个独立不可逆触发信号是否出现",
        "日常高频公开信号是否发生静默反转",
        "关键刚性阻断/否决门槛是否解除",
    ]


def adjudicate(
    evidence,
    debate,
    selected_stock_count=None,
    stock_threshold=None,
    trigger_min=None,
    fatigue_days=None,
    tree: IndicatorTree | None = None,
):
    stock_threshold = (
        settings.stock_threshold if stock_threshold is None else stock_threshold
    )
    trigger_min = settings.trigger_min if trigger_min is None else trigger_min
    fatigue_days = settings.fatigue_days if fatigue_days is None else fatigue_days

    active_stock = sum(e.modality.value == "HARD_STOCK_SHOW" for e in evidence)
    denominator = max(
        1, selected_stock_count if selected_stock_count is not None else active_stock
    )
    stock_ratio = round(min(active_stock / denominator, 1.0), 2)

    triggers = sum(e.modality.value == "HARD_CONSUMABLE_TRIGGER" for e in evidence)
    triggers += sum(
        e.silence_flip and e.modality.value != "HARD_CONSUMABLE_TRIGGER"
        for e in evidence
    )
    brakes = sum(e.modality.value == "PEACE_HARD_BRAKE" for e in evidence)
    soft_count = sum(e.modality.value == "NARRATIVE_SOFT" for e in evidence)

    if stock_ratio >= stock_threshold and triggers >= trigger_min and brakes == 0:
        verdict = Verdict.IMMINENT_STRIKE
    elif stock_ratio >= stock_threshold and triggers == 0 and brakes == 0:
        verdict = Verdict.COERCIVE_STACKING
    else:
        verdict = Verdict.ROUTINE_FRICTION

    fatigue = any(e.days_active >= fatigue_days for e in evidence)

    # Compute dynamic Say-Do Gap & confidence
    action_intensity = min(1.0, stock_ratio * 0.6 + min(triggers, 3) * 0.15)
    say_do_gap = (
        min(95, max(12, round(action_intensity * 65 + soft_count * 18)))
        if soft_count > 0
        else round(action_intensity * 35)
    )
    high_grade = sum(
        str(getattr(e.reliability, "value", e.reliability)) in ("A", "B")
        and e.accuracy <= 2
        for e in evidence
    )
    confidence = min(94, max(55, 62 + high_grade * 5 + min(len(evidence), 6) * 2))

    watchlist = _build_watchlist(evidence, tree)
    verdict_cn = VERDICT_LABELS[verdict]
    topic_line = f"- 研判议题: {tree.hypothesis}\n" if tree else ""

    md = (
        f"# 红蓝对抗研判报告\n\n"
        f"{topic_line}"
        f"- 规则版本: {settings.rule_version}\n"
        f"- 定性结论: {verdict_cn} ({verdict.value})\n"
        f"- 前置存量就绪度 (R_stock): {stock_ratio:.0%}\n"
        f"- 临界触发信号数 (I_trigger): {triggers}\n"
        f"- 刚性阻断约束数 (B_blocker): {brakes}\n"
        f"- 言行背离度 (Say-Do Gap): {say_do_gap}\n"
        f"- 常态化脱敏风险 (Fatigue): {'已触发' if fatigue else '未触发'}\n"
    )

    return Report(
        verdict=verdict,
        confidence=confidence,
        stock_ratio=stock_ratio,
        trigger_count=triggers,
        brake_count=brakes,
        say_do_gap=say_do_gap,
        fatigue=fatigue,
        evidence=evidence,
        debate=debate,
        watchlist=watchlist,
        rule_version=settings.rule_version,
        markdown=md,
    )
