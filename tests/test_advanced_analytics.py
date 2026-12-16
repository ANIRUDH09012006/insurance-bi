from src.advanced_analytics import one_step_at_a_time
import pytest

def test_rolling_no_lookahead_and_seasonality():
    pattern = list(range(100,112))
    pristine=pattern*3
    matched = one_step_at_a_time(pristine)
    assert all(r["actual"]==r["seasonal_naive"]==r["seasonal_level"] for r in matched)
    spiked=pristine.copy()
    spiked[24] *= 10
    changed=one_step_at_a_time(spiked)
    assert changed[0]["seasonal_level"] == matched[0]["seasonal_level"]
    assert changed[1]["trailing_mean"] != matched[1]["trailing_mean"]
    assert changed[0]["anomaly_flag"] is None  # zero historical MAD has no eligible score

def test_robust_anomaly_calibration():
    series=[100+(i%4) for i in range(12)] + [100+(i%7) for i in range(12)] + [1000]
    assert one_step_at_a_time(series)[0]["anomaly_flag"] is True
    with pytest.raises(ValueError):
        one_step_at_a_time(series[:20])
