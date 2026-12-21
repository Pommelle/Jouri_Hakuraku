import json
from app.services.source_adapters import (
    parse_csv,
    parse_gis_sensor,
    parse_json,
    parse_market_l2,
    parse_rss,
    parse_social_feed,
)
from app.schemas.sources import SourceConfigIn


def config(kind):
    return SourceConfigIn(
        source_id="fixture", name="Fixture", kind=kind, endpoint="mock://fixture"
    )


def test_json_adapter_normalizes_items():
    result = parse_json(config("api"), '{"items":[{"title":"A","value":1}]}')
    assert len(result) == 1
    assert result[0].title == "A"
    assert result[0].metadata["adapter"] == "json"


def test_csv_adapter_normalizes_rows():
    result = parse_csv(config("file"), "title,body\nA,hello\n")
    assert result[0].title == "A"
    assert '"body": "hello"' in result[0].content


def test_rss_adapter_normalizes_items():
    result = parse_rss(
        config("rss"),
        "<rss><channel><item><title>A</title><description>B</description></item></channel></rss>",
    )
    assert result[0].title == "A"
    assert result[0].content == "B"


def test_social_feed_adapter_maps_admiralty():
    payload = json.dumps(
        [
            {
                "post_id": "x-101",
                "platform": "x_feed",
                "author_tier": "osint_verified",
                "timestamp": "2026-11-13T14:20:00Z",
                "text": "重型运输机夜间连续起降",
                "independent_confirmations": 4,
                "media_attached": True,
                "indicator_id": "mil-04",
            }
        ]
    )
    result = parse_social_feed(config("social_feed"), payload)
    assert len(result) == 1
    assert result[0].metadata["reliability"] == "B"
    assert result[0].metadata["accuracy"] == 2
    assert result[0].metadata["indicator_id"] == "mil-04"


def test_gis_sensor_adapter_detects_silence_flip():
    payload = json.dumps(
        [
            {
                "aoi_id": "aoi-hormuz-north",
                "aoi_name": "波斯湾北部巡逻空域",
                "sensor_type": "adsb",
                "timestamp": "2026-11-13T15:00:00Z",
                "current_count": 0,
                "baseline_14d_avg": 16.5,
                "anomaly_type": "drop_to_zero",
                "indicator_id": "trg-01",
            }
        ]
    )
    result = parse_gis_sensor(config("gis_sensor"), payload)
    assert len(result) == 1
    assert result[0].metadata["silence_flip"] is True
    assert result[0].metadata["reliability"] == "A"


def test_market_l2_adapter_parses_z_score():
    payload = json.dumps(
        [
            {
                "symbol": "BRENT-DEC26",
                "venue": "ICE_L2",
                "timestamp": "2026-11-13T15:10:00Z",
                "metric": "bid_depth_drop_pct",
                "current_value": -68.4,
                "z_score": 3.8,
                "spread_bps": 42.0,
                "indicator_id": "trg-04",
            }
        ]
    )
    result = parse_market_l2(config("market_l2"), payload)
    assert len(result) == 1
    assert result[0].metadata["reliability"] == "A"
    assert result[0].metadata["accuracy"] == 1
    assert result[0].needs_review is False
