from app.agents.purple_arbiter import adjudicate
from app.schemas.evidence import Evidence
from app.schemas.indicator_tree import SignalModality


def evidence(modality, evidence_id, silence=False):
    return Evidence(
        id=evidence_id,
        indicator_id=evidence_id,
        title=evidence_id,
        excerpt="fixture",
        source="fixture",
        modality=modality,
        captured_at="2026-11-09T00:00:00Z",
        silence_flip=silence,
    )


def test_rule_a_imminent_strike():
    items = [
        evidence(SignalModality.HARD_STOCK_SHOW, "stock-1"),
        evidence(SignalModality.HARD_STOCK_SHOW, "stock-2"),
        evidence(SignalModality.HARD_CONSUMABLE_TRIGGER, "trigger-1"),
        evidence(SignalModality.HARD_CONSUMABLE_TRIGGER, "trigger-2"),
    ]
    report = adjudicate(items, [], selected_stock_count=2)
    assert report.verdict.value == "IMMINENT_STRIKE"


def test_rule_b_coercive_stacking():
    items = [evidence(SignalModality.HARD_STOCK_SHOW, "stock-1")]
    report = adjudicate(items, [], selected_stock_count=1)
    assert report.verdict.value == "COERCIVE_STACKING"


def test_rule_c_brake_overrides():
    items = [
        evidence(SignalModality.HARD_STOCK_SHOW, "stock-1"),
        evidence(SignalModality.PEACE_HARD_BRAKE, "brake-1"),
    ]
    report = adjudicate(items, [], selected_stock_count=1)
    assert report.verdict.value == "ROUTINE_FRICTION"
